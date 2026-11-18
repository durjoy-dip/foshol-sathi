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


@pytest.mark.parametrize("end_wait", ["timeout", "cancel"])
def test_inference_wait_ends_without_releasing_background_job(monkeypatch, end_wait):
    entered = threading.Event()
    release = threading.Event()
    calls = []

    def rank(observations, cards, context):
        calls.append(cards)
        if len(calls) == 1:
            entered.set()
            assert release.wait(5)
        return cards

    async def scenario():
        monkeypatch.setattr(advisory, "_job", None)
        monkeypatch.setattr(advisory, "INFERENCE_DEADLINE", 0.1 if end_wait == "timeout" else 5)
        monkeypatch.setattr(local_model, "available", lambda: True)
        monkeypatch.setattr(local_model, "rank", rank)
        data = Input(crop="tomato", district_id="dhaka", symptoms=["spots"])
        settings = Settings(local_ai=True)
        task = asyncio.create_task(advisory.advise(data, settings))
        try:
            assert await asyncio.to_thread(entered.wait, 1)
            if end_wait == "cancel":
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                assert (await task)[-1].mode == "source_lookup"
            job = advisory._job
            assert not job.done()
            for _ in range(2):
                assert (await advisory.advise(data, settings))[-1].mode == "source_lookup"
            assert advisory._job is job
            assert len(calls) == 1
        finally:
            release.set()
            if advisory._job is not None:
                await asyncio.wrap_future(advisory._job)
        assert (await advisory.advise(data, settings))[-1].mode == "ai_selection"
        assert len(calls) == 2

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
