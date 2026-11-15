import asyncio
import threading

import pytest

from services.api import advisory, local_model, weather
from services.api.main import Settings
from services.api.schemas import Input, Weather


@pytest.mark.parametrize("rain", [0, 4, None])
def test_context_changes_applicability(rain):
    w = (
        Weather(status="unavailable")
        if rain is None
        else Weather(status="available", precipitation_mm=rain)
    )
    data = Input(crop="tomato", district_id="dhaka", symptoms=["spots"])
    _, cards, sources, _ = asyncio.run(advisory.advise(data, Settings(), w))
    assert (cards[0]["id"] == "drainage") == bool(rain)
    assert all(
        c["applicability_bn"] and set(c["source_ids"]) <= {s["id"] for s in sources} for c in cards
    )
    data.symptoms = ["waterlogged"]
    assert asyncio.run(advisory.advise(data, Settings(), w))[1][0]["id"] == "drainage"


def test_timeout_retains_single_job_until_completion(monkeypatch):
    entered = threading.Event()
    release = threading.Event()

    def slow(*args):
        entered.set()
        release.wait(2)
        return []

    async def scenario():
        monkeypatch.setattr(advisory, "INFERENCE_DEADLINE", 0.03)
        monkeypatch.setattr(local_model, "rank", slow)
        with pytest.raises(TimeoutError):
            await advisory.bounded_rank([], [], {})
        assert entered.is_set()
        with pytest.raises(RuntimeError, match="busy"):
            await advisory.bounded_rank([], [], {})
        release.set()
        await asyncio.sleep(0.05)
        assert advisory._job.done()

    asyncio.run(scenario())


def test_api_weather_precedes_reasoning(monkeypatch):
    from fastapi.testclient import TestClient

    from services.api import main

    async def forecast(district):
        assert district == "dhaka"
        return Weather(status="available", precipitation_mm=5)

    monkeypatch.setattr(weather, "forecast", forecast)
    with TestClient(main.create_app(Settings(weather_enabled=True))) as client:
        body = client.post(
            "/api/v1/analyze",
            data={"crop": "tomato", "district_id": "dhaka", "symptoms": '["spots"]'},
        ).json()
    assert body["advice"][0]["id"] == "drainage"
    assert "বৃষ্টির পূর্বাভাস" in body["advice"][0]["applicability_bn"]
    assert body["weather"]["status"] == "available"
