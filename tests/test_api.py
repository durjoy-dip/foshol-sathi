"""Public advisory API checks."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from services.api.advisory import load_knowledge
from services.api.main import BODY_LIMIT, Settings, create_app


@pytest.fixture
def client():
    with TestClient(create_app(Settings())) as c:
        yield c


def submit(client, symptoms=None, **kw):
    data = {"crop": "tomato", "district_id": "dhaka", "symptoms": json.dumps(symptoms or ["spots"])}
    data.update(kw.pop("data", {}))
    return client.post("/api/v1/analyze", data=data, **kw)


def test_health_options_and_real_fallback(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/api/v1/options").json()["photo_analysis"] == "disabled"
    assert len(client.get("/api/v1/options").json()["symptoms"]) == 6
    r = submit(client).json()
    assert r["ai"]["mode"] == "source_lookup" and r["ai"]["model"] is None
    assert r["image"]["status"] == "not_provided"
    assert r["status"] == "unknown" and r["finding"] is None
    assert r["advice"] and r["sources"]
    assert r["weather"]["status"] == "disabled"


@pytest.mark.parametrize(
    "fields",
    [
        {"crop": "rice"},
        {"symptoms": "bad-json"},
        {"symptoms": '["unknown"]'},
        {"symptoms": '["spots","spots"]'},
        {"symptoms": '["unsure","spots"]'},
        {"district_id": "invalid"},
        {"extra": "value"},
    ],
)
def test_input_validation(client, fields):
    r = submit(client, data=fields)
    assert r.status_code == 422
    assert r.json()["error"]["message_bn"]


def test_citations_are_subset_of_reviewed_knowledge(client):
    kb = load_knowledge()
    cards = {c["id"]: c for c in kb["cards"]}
    r = submit(client, ["waterlogged"]).json()
    assert [c["id"] for c in r["advice"]] == ["drainage"]
    for card in r["advice"]:
        assert card["text_bn"] == cards[card["id"]]["text_bn"]
        assert set(card["source_ids"]) <= {s["id"] for s in r["sources"]}
    assert all(s["url"].startswith("https://") for s in r["sources"])


@pytest.mark.parametrize("field", ["image", "another_file"])
def test_upload_rejected_before_file_storage_or_decoding(client, monkeypatch, field):
    from PIL import Image
    from starlette import formparsers

    def forbidden(*args, **kwargs):
        pytest.fail("Public upload reached file storage or decoding")

    monkeypatch.setattr(formparsers, "SpooledTemporaryFile", forbidden)
    monkeypatch.setattr(Image, "open", forbidden)
    r = submit(client, files={field: ("example.jpg", b"test file", "image/jpeg")})
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "uploads_disabled"
    assert submit(client, data={"image": "image text"}).status_code == 415


def test_total_request_limit(client):
    assert client.post("/api/v1/analyze", content=b"x" * (BODY_LIMIT + 1)).status_code == 413


def test_chunked_request_limit_without_content_length(client):
    boundary = b"FOSHOL"
    chunks = [
        b'--FOSHOL\r\nContent-Disposition: form-data; name="symptoms"\r\n\r\n'
    ]
    chunks += [b"x" * (BODY_LIMIT // 2)] * 2
    chunks += [b"\r\n--FOSHOL--\r\n"]
    r = client.post(
        "/api/v1/analyze",
        content=iter(chunks),
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary.decode()},
    )
    assert r.status_code == 413


def test_cors_and_rate_limit(client):
    good = client.get("/api/v1/options", headers={"Origin": "http://localhost:5173"})
    assert good.headers["access-control-allow-origin"] == "http://localhost:5173"
    bad = client.get("/api/v1/options", headers={"Origin": "https://evil.invalid"})
    assert "access-control-allow-origin" not in bad.headers
    for _ in range(10):
        assert submit(client).status_code == 200
    assert submit(client).status_code == 429


@pytest.mark.parametrize(
    "reply,reason",
    [
        ({"advice_ids": ["wet-foliage"]}, "completed"),
        ({"advice_ids": ["invented-treatment"]}, "provider_failed"),
        ({"advice_ids": ["wet-foliage"], "diagnosis": "healthy"}, "provider_failed"),
    ],
)
def test_optional_ai_selection_grounding_with_mock_provider(monkeypatch, reply, reason):
    # Mock responses test protocol only; not evidence that live AI works.
    from services.api import advisory

    original = httpx.AsyncClient

    def handler(request):
        assert request.url.path == "/api/chat"
        return httpx.Response(
            200,
            json={"model": "test-model", "done": True, "message": {"content": json.dumps(reply)}},
        )

    monkeypatch.setattr(
        advisory.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )
    with TestClient(create_app(Settings(ollama_model="test-model"))) as c:
        body = submit(c).json()
        assert body["ai"]["reason"] == reason
        assert body["finding"] is None
        assert all(a["id"] in {x["id"] for x in load_knowledge()["cards"]} for a in body["advice"])


def test_ai_unavailable_returns_visible_fallback(monkeypatch):
    from services.api import advisory

    original = httpx.AsyncClient

    def handler(request):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(
        advisory.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )
    with TestClient(create_app(Settings(ollama_model="test-model"))) as c:
        r = submit(c)
        assert r.status_code == 200
        assert r.json()["ai"]["mode"] == "source_lookup"
        assert r.json()["ai"]["reason"] == "provider_failed"


def test_missing_knowledge_is_service_error(client, monkeypatch):
    from services.api import advisory

    monkeypatch.setattr(advisory, "KB_PATH", Path("/missing-knowledge.json"))
    assert submit(client).status_code == 503


def test_local_only_provider_configuration(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "https://outside.invalid")
    with pytest.raises(ValueError, match="local"):
        Settings.from_env()


def test_server_trusts_only_configured_proxy_peers(monkeypatch):
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    from services.api.serve import server_config

    monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "*")
    config = server_config()
    assert not config.proxy_headers and config.forwarded_allow_ips == []
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "192.0.2.1, ::1")
    config = server_config()
    assert config.proxy_headers and config.workers == 1
    app = ProxyHeadersMiddleware(create_app(Settings()), trusted_hosts=config.forwarded_allow_ips)
    # Exercise the same ASGI peer/header boundary as the selected server config.
    def post(c, address):
        return c.post("/api/v1/assistant", headers={"X-Forwarded-For": address},
                      json={"district_id": "dhaka", "crop": "potato", "question": "সেচ দেব?"})

    with TestClient(app, client=("192.0.2.2", 12000)) as direct:
        for i in range(10):
            assert post(direct, f"198.51.100.{i+1}").status_code == 200
        limited = post(direct, "198.51.100.11")
        assert limited.status_code == 429 and 1 <= int(limited.headers["Retry-After"]) <= 60
    with TestClient(app, client=("192.0.2.1", 12001)) as proxy:
        assert post(proxy, "192.0.2.2").status_code == 429
        assert post(proxy, "192.0.2.3").status_code == 200
    for invalid in ["*", "0.0.0.0/0", "not-an-address"]:
        monkeypatch.setenv("TRUSTED_PROXY_IPS", invalid)
        with pytest.raises(ValueError):
            server_config()
