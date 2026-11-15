"""Live local text-model checks, explicitly separate from mocked provider tests."""

import pytest
from fastapi.testclient import TestClient

from services.api import local_model
from services.api.advisory import load_knowledge
from services.api.main import Settings, create_app


@pytest.mark.skipif(
    not local_model.available(), reason="Optional pinned local text model not downloaded"
)
@pytest.mark.parametrize("observations", ['["spots"]', '["waterlogged"]'])
def test_real_pretrained_local_advisory_inference(observations):
    with TestClient(create_app(Settings(local_ai=True))) as client:
        response = client.post(
            "/api/v1/analyze",
            data={"crop": "tomato", "district_id": "dhaka", "symptoms": observations},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["ai"]["mode"] == "ai_selection"
    assert body["ai"]["method"] == "local_reranking"
    assert body["ai"]["model"].endswith(local_model.LOCK["revision"])
    assert body["finding"] is None and body["status"] == "unknown"
    knowledge = {c["id"]: c for c in load_knowledge()["cards"]}
    assert all(a["text_bn"] == knowledge[a["id"]]["text_bn"] for a in body["advice"])


def test_missing_local_artifacts_remains_honest_fallback(monkeypatch):
    monkeypatch.setattr(local_model, "available", lambda: False)
    with TestClient(create_app(Settings(local_ai=True))) as client:
        body = client.post(
            "/api/v1/analyze",
            data={"crop": "tomato", "district_id": "dhaka", "symptoms": '["spots"]'},
        ).json()
    assert body["ai"]["mode"] == "source_lookup"
    assert body["ai"]["reason"] == "not_configured"


def test_invalid_local_artifacts_do_not_create_fake_ai(monkeypatch):
    monkeypatch.setattr(local_model, "available", lambda: True)

    def invalid(*args):
        raise ValueError("Hash mismatch")

    monkeypatch.setattr(local_model, "rank", invalid)
    with TestClient(create_app(Settings(local_ai=True))) as client:
        body = client.post(
            "/api/v1/analyze",
            data={"crop": "tomato", "district_id": "dhaka", "symptoms": '["spots"]'},
        ).json()
    assert body["ai"]["mode"] == "source_lookup"
    assert body["ai"]["reason"] == "provider_failed"


def test_explicit_lookup_disables_all_model_providers(monkeypatch):
    monkeypatch.setenv("ADVISORY_AI_MODE", "lookup")
    monkeypatch.setenv("OLLAMA_MODEL", "example-configured-model")
    settings = Settings.from_env()
    assert not settings.local_ai
    assert not settings.ollama_model
