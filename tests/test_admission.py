import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from services.api import admission, main, weather
from services.api.main import Settings, create_app

HEALTH_PATH = "/api/v1/crop-health"
ASSISTANT_PATH = "/api/v1/assistant"
ANALYZE_PATH = "/api/v1/analyze"
HEALTH_PAYLOAD = {"crop": "tomato", "symptoms": ["spots"]}


def test_azure_forwarded_address_isolated_by_client():
    with TestClient(create_app(Settings(azure_ingress=True))) as client:
        for i in range(admission.CLIENT_LIMIT):
            response = client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers={"X-Forwarded-For": f"198.51.100.{i + 1}, 192.0.2.1"},
            )
            assert response.status_code == 200
        response = client.post(
            ASSISTANT_PATH,
            json={},
            headers={"X-Forwarded-For": "203.0.113.1, ::ffff:192.0.2.1"},
        )
        assert response.status_code == 429
        assert 1 <= int(response.headers["Retry-After"]) <= admission.WINDOW
        assert (
            client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers={"X-Forwarded-For": "192.0.2.2"},
            ).status_code
            == 200
        )


def test_ipv6_addresses_within_a_prefix_share_a_quota():
    with TestClient(create_app(Settings(azure_ingress=True))) as client:
        for i in range(admission.CLIENT_LIMIT):
            response = client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers={"X-Forwarded-For": f"2001:db8:1::{i + 1}"},
            )
            assert response.status_code == 200
        assert (
            client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers={"X-Forwarded-For": "2001:db8:1::20"},
            ).status_code
            == 429
        )
        assert (
            client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers={"X-Forwarded-For": "2001:db8:2::1"},
            ).status_code
            == 200
        )


@pytest.mark.parametrize(
    "headers",
    [
        [],
        [("x-forwarded-for", "192.0.2.1, ")],
        [("x-forwarded-for", "192.0.2.1:1234")],
        [("x-forwarded-for", "fe80::1%eth0")],
        [("x-forwarded-for", "192.0.2.1"), ("x-forwarded-for", "192.0.2.2")],
    ],
)
def test_invalid_forwarded_metadata_rejected_only_for_protected_requests(headers):
    with TestClient(create_app(Settings(azure_ingress=True))) as client:
        assert client.get("/healthz", headers=headers).status_code == 200
        response = client.post(HEALTH_PATH, headers=headers, json=HEALTH_PAYLOAD)
        assert (response.status_code, response.json()["error"]["code"]) == (400, "invalid_client")


def test_azure_mode_keeps_server_proxy_rewriting_off(monkeypatch):
    from services.api.serve import server_config

    monkeypatch.setenv("AZURE_INGRESS_CLIENT_IP", "true")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "*")
    monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)
    assert Settings.from_env().azure_ingress
    config = server_config()
    assert config.workers == 1
    assert not config.proxy_headers
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "192.0.2.1")
    with pytest.raises(ValueError, match="TRUSTED_PROXY_IPS"):
        server_config()


def test_app_quota_counts_invalid_attempts_and_expires(monkeypatch):
    clock = [200.0]
    monkeypatch.setattr(admission, "monotonic", lambda: clock[0])
    with TestClient(create_app(Settings(azure_ingress=True))) as client:
        paths = [ANALYZE_PATH, ASSISTANT_PATH, HEALTH_PATH]
        for i in range(admission.APP_LIMIT):
            response = client.post(
                paths[i % len(paths)],
                json={},
                headers={"X-Forwarded-For": f"192.0.2.{i + 1}"},
            )
            assert response.status_code == 422
        headers = {"X-Forwarded-For": "192.0.2.80"}
        response = client.post(HEALTH_PATH, json=HEALTH_PAYLOAD, headers=headers)
        assert response.status_code == 429
        assert response.headers["Retry-After"] == "60"
        assert client.get("/healthz").status_code == 200
        clock[0] += 59.25
        assert (
            client.post(
                HEALTH_PATH,
                json=HEALTH_PAYLOAD,
                headers=headers,
            ).headers["Retry-After"]
            == "1"
        )
        clock[0] += 0.75
        assert client.post(HEALTH_PATH, json=HEALTH_PAYLOAD, headers=headers).status_code == 200


def test_assistant_accepts_maximum_valid_length_with_ascii_escaped_unicode():
    text = "𑄇" * 600
    body = json.dumps(
        {"crop": "tomato", "district_id": "dhaka", "question": text, "history": [text] * 6},
        ensure_ascii=True,
    )
    with TestClient(create_app(Settings())) as client:
        result = client.post(
            ASSISTANT_PATH, content=body, headers={"Content-Type": "application/json"}
        )
    assert result.status_code == 200


def test_body_slots_release_after_timeout_disconnect_and_oversize(monkeypatch):
    monkeypatch.setattr(admission, "BODY_TIMEOUT", 0.05)

    async def endpoint(scope, receive, send):
        assert await receive() == {"type": "http.request", "body": b"{}", "more_body": False}
        await admission.request_error(422, "invalid_input")(scope, receive, send)

    async def scenario():
        app = admission.AdvisoryAdmission(endpoint, azure_ingress=False)
        scope = {"type": "http", "method": "POST", "path": ASSISTANT_PATH, "headers": []}
        entered = [asyncio.Event(), asyncio.Event()]
        never = asyncio.Event()

        async def call(receive):
            sent = []

            async def send(message):
                sent.append(message)

            await app(scope, receive, send)
            return sent

        async def stalled(event):
            event.set()
            await never.wait()

        tasks = [asyncio.create_task(call(lambda event=event: stalled(event))) for event in entered]
        await asyncio.gather(*(event.wait() for event in entered))

        async def unread():
            pytest.fail("Rejected request was read before admission")

        rejected = await call(unread)
        assert rejected[0]["status"] == 429
        assert (b"retry-after", b"1") in rejected[0]["headers"]
        for timed_out in await asyncio.gather(*tasks):
            assert timed_out[0]["status"] == 408
        assert app.in_flight == 0

        async def disconnected():
            return {"type": "http.disconnect"}

        assert await call(disconnected) == []
        assert app.in_flight == 0

        async def stream(chunks):
            iterator = iter(chunks)

            async def receive():
                return next(iterator)

            return await call(receive)

        result = await stream(
            [
                {"type": "http.request", "body": b"x" * admission.BODY_LIMIT, "more_body": True},
                {"type": "http.request", "body": b"x", "more_body": False},
            ]
        )
        assert result[0]["status"] == 413
        assert app.in_flight == 0
        result = await stream(
            [
                {"type": "http.request", "body": b"{", "more_body": True},
                {"type": "http.request", "body": b"}", "more_body": False},
            ]
        )
        assert result[0]["status"] == 422
        assert app.in_flight == 0

    asyncio.run(scenario())


def test_analysis_timeout_releases_admission_slot(monkeypatch):
    async def slow(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(main, "ANALYZE_TIMEOUT", 0.01)
    monkeypatch.setattr(weather, "forecast", slow)
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        for _ in range(admission.REQUEST_SLOTS + 1):
            response = client.post(ANALYZE_PATH, data={"crop": "tomato", "district_id": "dhaka"})
            assert (response.status_code, response.json()["error"]["code"]) == (503, "unavailable")
        assert client.post(HEALTH_PATH, json=HEALTH_PAYLOAD).status_code == 200


def test_azure_readiness_rechecks_after_ttl(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "ROOT", tmp_path)
    for subdir in ("assets", "licenses"):
        (tmp_path / "apps" / "web" / "dist" / subdir).mkdir(parents=True)
    checks = []
    clock = [100.0]

    def verify(path):
        checks.append(path)
        if len(checks) > 1:
            raise OSError("asset missing")

    monkeypatch.setattr(main, "verify_frontend", verify)
    monkeypatch.setattr(main, "monotonic", lambda: clock[0])
    with TestClient(create_app(Settings(azure_ingress=True))) as client:
        assert client.get("/readyz").status_code == client.get("/readyz").status_code == 200
        assert len(checks) == 1
        clock[0] += main.READY_CHECK_TTL
        assert client.get("/readyz").status_code == client.get("/readyz").status_code == 503
        assert len(checks) == 2
