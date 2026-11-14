"""API checks use synthetic image fixtures only for upload security, never model accuracy."""

import io
import json
import tempfile
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from services.api.advisory import load_knowledge
from services.api.main import BODY_LIMIT, Settings, create_app


@pytest.fixture
def client():
    with TestClient(create_app(Settings())) as c:
        yield c


def submit(client, symptoms=None, **kw):
    data = {"crop": "tomato", "symptoms": json.dumps(symptoms or ["spots"])}
    data.update(kw.pop("data", {}))
    return client.post("/api/v1/analyze", data=data, **kw)


def photo(size=(640, 640), fmt="JPEG"):
    b = io.BytesIO()
    Image.new("RGB", size, "green").save(b, format=fmt)
    return b.getvalue()


def test_health_options_and_real_fallback(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").json()["ai_configured"] is False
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
        {"crop": "potato"},
        {"symptoms": "bad-json"},
        {"symptoms": "[]"},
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


def test_valid_photo_never_runs_disease_classifier_or_saves_upload(client, monkeypatch):
    import ml.inference

    monkeypatch.setattr(
        ml.inference, "Classifier", lambda *a: pytest.fail("Disease classifier used")
    )
    before = set(Path(tempfile.gettempdir()).glob("foshol-*.image"))
    r = submit(client, files={"image": ("../../bad.jpg", photo(), "image/jpeg")})
    assert r.status_code == 200
    body = r.json()
    assert body["image"]["status"] == "validated_not_analyzed"
    assert not body["image"]["analyzed_by_model"]
    assert body["finding"] is None
    assert not any(
        k in json.dumps(body)
        for k in ["confidence", "logits", "scores", "healthy_appearance", "bacterial_spot"]
    )
    assert set(Path(tempfile.gettempdir()).glob("foshol-*.image")) == before


@pytest.mark.parametrize(
    "payload,expected",
    [
        (b"<svg/>", 422),
        (photo(fmt="GIF"), 415),
        (photo((64, 64)), 422),
        (b"", 422),
        (b"x" * (5 * 1024**2 + 1), 413),
    ],
)
def test_upload_rejections(client, payload, expected):
    before = set(Path(tempfile.gettempdir()).glob("foshol-*.image"))
    r = submit(client, files={"image": ("leaf.jpg", payload, "image/jpeg")})
    assert r.status_code == expected
    assert set(Path(tempfile.gettempdir()).glob("foshol-*.image")) == before


def test_animated_upload_rejected(client):
    b = io.BytesIO()
    Image.new("RGB", (300, 300), "red").save(
        b,
        format="WEBP",
        save_all=True,
        append_images=[Image.new("RGB", (300, 300), "blue")],
        duration=100,
    )
    assert (
        submit(client, files={"image": ("a.webp", b.getvalue(), "image/webp")}).status_code == 415
    )


def test_total_request_limit_and_multiple_files(client):
    assert client.post("/api/v1/analyze", content=b"x" * (BODY_LIMIT + 1)).status_code == 413
    assert (
        submit(
            client, files=[("image", ("a.jpg", photo())), ("image", ("b.jpg", photo()))]
        ).status_code
        == 400
    )


def test_chunked_request_limit_without_content_length(client):
    boundary = b"FOSHOL"
    chunks = [
        b'--FOSHOL\r\nContent-Disposition: form-data; name="image"; filename="leaf.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
    ]
    chunks += [b"x" * (1024**2)] * 7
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
