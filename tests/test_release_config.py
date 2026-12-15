"""Local startup and response policies for the public, single-worker app."""

import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from services.api import environment
from services.api.main import Settings, create_app
from services.api.serve import server_config


@pytest.fixture
def local_env(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    monkeypatch.setattr(environment, "ENV_FILE", path)
    with patch.dict(os.environ, {}, clear=True):
        yield path


def test_serve_loads_allowed_settings_before_binding(local_env):
    local_env.write_text(
        """
        # Offline test
        BIND_HOST = '127.0.0.2'
        PORT="9754"
        CORS_ORIGINS=https://one.example, https://two.example
        OLLAMA_URL=http://localhost:11435/
        OLLAMA_MODEL='local-model'
        ADVISORY_AI_MODE=auto
        MET_CONTACT="https://example.org/?a=b"
        WEATHER_ENABLED=true
        MET_TERMS_ACCEPTED=true
        AZURE_INGRESS_CLIENT_IP=true
        TRUSTED_PROXY_IPS=192.0.2.1
        FORWARDED_ALLOW_IPS=*
        UNRELATED=unused
        """
    )
    config = server_config()
    assert (config.host, config.port, config.workers) == ("127.0.0.2", 9754, 1)
    assert not config.proxy_headers
    settings = Settings.from_env()
    assert settings.origins == ("https://one.example", "https://two.example")
    assert settings.ollama_url == "http://localhost:11435"
    assert settings.ollama_model == "local-model"
    assert settings.weather_enabled and not settings.azure_ingress
    assert os.environ["MET_CONTACT"] == "https://example.org/?a=b"
    assert not {"TRUSTED_PROXY_IPS", "FORWARDED_ALLOW_IPS", "UNRELATED"} & os.environ.keys()


def test_environment_precedence_and_default_port(local_env):
    assert server_config().port == 8765
    os.environ.update(PORT="8080", ADVISORY_AI_MODE="lookup", WEATHER_ENABLED="false")
    local_env.write_text(
        "PORT=9000\nADVISORY_AI_MODE=auto\nOLLAMA_MODEL=foo\n"
        "MET_TERMS_ACCEPTED=true\nWEATHER_ENABLED=true\nMET_CONTACT=test@example.org\n"
    )
    assert server_config().port == 8080
    settings = Settings.from_env()
    assert not settings.local_ai and not settings.ollama_model and not settings.weather_enabled


@pytest.mark.parametrize("line", ["OLLAMA_URL=https://remote.example", "CORS_ORIGINS=*"])
def test_file_cannot_skip_settings_validation(local_env, line):
    local_env.write_text(line)
    environment.load_local_env()
    with pytest.raises(ValueError):
        Settings.from_env()


def assert_headers(response):
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Permissions-Policy"] == "camera=(), geolocation=(), microphone=(self)"


def test_headers_cover_html_api_assets_and_rejections():
    with TestClient(create_app(Settings())) as client:
        for path in (
            "/",
            "/docs",
            "/licenses/PHOTOGRAPHY.txt",
            "/api/docs",
            "/api/redoc",
            "/readyz",
            "/healthz",
            "/api/v1/system-summary",
            "/missing",
        ):
            assert_headers(client.get(path))
        preflight = client.options(
            "/mcp",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert preflight.headers["access-control-allow-origin"] == "http://localhost:5173"
        assert_headers(preflight)
        for response, status in (
            (client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}), 200),
            (client.post("/api/v1/inputs/guide", json={}), 422),
            (client.post("/mcp", content=b"x" * 65537), 413),
            (client.post("/api/v1/analyze", files={"image": b"x"}), 415),
        ):
            assert response.status_code == status
            assert_headers(response)


def test_headers_on_rate_limit_and_unhandled_error():
    app = create_app(Settings())

    @app.get("/test-failure")
    async def fail():
        raise RuntimeError("private detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        error = client.get("/test-failure")
        assert error.status_code == 500 and "private detail" not in error.text
        assert_headers(error)
        for _ in range(10):
            assert (
                client.post("/mcp", json={"jsonrpc": "2.0", "method": "ping", "id": 1}).status_code
                == 200
            )
        limited = client.post("/api/v1/crop-health", json={})
        assert limited.status_code == 429 and int(limited.headers["retry-after"]) >= 1
        assert_headers(limited)
