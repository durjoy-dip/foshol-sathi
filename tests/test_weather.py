"""Mocked forecast fixtures test integration contracts, not live weather availability."""

import asyncio
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from services.api import weather
from services.api.main import Settings


def test_weather_requires_explicit_terms_confirmation(monkeypatch):
    monkeypatch.setenv("WEATHER_ENABLED", "true")
    monkeypatch.delenv("WEATHER_TERMS_CONFIRMED", raising=False)
    assert not Settings.from_env().weather_enabled
    monkeypatch.setenv("WEATHER_TERMS_CONFIRMED", "true")
    assert Settings.from_env().weather_enabled


@pytest.mark.parametrize("kind", ["valid", "stale", "missing", "bad_unit", "network"])
def test_weather_validates_forecast_and_degrades_gracefully(monkeypatch, kind):
    original = httpx.AsyncClient
    now = datetime.now(timezone(timedelta(hours=6))).replace(minute=0, second=0, microsecond=0)
    if kind == "stale":
        now -= timedelta(days=3)
    payload = {
        "timezone": "Asia/Dhaka",
        "hourly_units": {"precipitation": "mm"},
        "hourly": {
            "time": [(now + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(24)],
            "precipitation": [0.5] * 24,
        },
    }
    if kind == "missing":
        payload = {}
    if kind == "bad_unit":
        payload["hourly_units"]["precipitation"] = "inch"

    def handler(request):
        assert request.url.host == "api.open-meteo.com"
        assert request.url.params["timezone"] == "Asia/Dhaka"
        if kind == "network":
            raise httpx.ConnectError("unavailable")
        return httpx.Response(200, json=payload)

    monkeypatch.setattr(
        weather.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )
    weather._cache.clear()
    result = asyncio.run(weather.forecast("pirojpur"))
    assert result.status == ("available" if kind == "valid" else "unavailable")
    if result.status == "available":
        assert result.precipitation_mm == 12
        assert result.retrieved_at and result.forecast_start and result.forecast_end
        assert result.advice_source_ids == ["bamis-tomato"]
    assert asyncio.run(weather.forecast(None)).status == "no_location"


def test_weather_outage_does_not_block_advice(monkeypatch):
    from fastapi.testclient import TestClient

    from services.api.main import create_app
    from services.api.schemas import Weather

    async def failed(district):
        return Weather(status="unavailable")

    monkeypatch.setattr(weather, "forecast", failed)
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        r = client.post(
            "/api/v1/analyze",
            data={"crop": "tomato", "symptoms": '["spots"]', "district_id": "pirojpur"},
        )
        assert r.status_code == 200
        assert r.json()["advice"]
        assert r.json()["weather"]["status"] == "unavailable"
