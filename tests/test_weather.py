"""MET fixtures are test data, not live forecasts."""

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from services.api import weather


def payload(now, district="dhaka", rain=1):
    start = now.replace(minute=0, second=0, microsecond=0)
    return {
        "geometry": {
            "coordinates": [weather.DISTRICTS[district][2], weather.DISTRICTS[district][1], 0]
        },
        "properties": {
            "meta": {
                "updated_at": start.isoformat(),
                "units": {
                    "air_temperature": "celsius",
                    "relative_humidity": "%",
                    "precipitation_amount": "mm",
                },
            },
            "timeseries": [
                {
                    "time": (start + timedelta(hours=i)).isoformat(),
                    "data": {
                        "instant": {"details": {"air_temperature": 25, "relative_humidity": 80}},
                        "next_1_hours": {"details": {"precipitation_amount": rain}},
                    },
                }
                for i in range(27)
            ],
        },
    }


@pytest.mark.parametrize("kind", ["valid", "duplicate", "coordinates", "stale", "nan"])
def test_met_validation(kind):
    now = datetime.now(UTC)
    p = payload(now)
    if kind == "duplicate":
        p["properties"]["timeseries"][5]["time"] = p["properties"]["timeseries"][4]["time"]
    if kind == "coordinates":
        p["geometry"]["coordinates"][0] = 0
    if kind == "stale":
        p["properties"]["meta"]["updated_at"] = (now - timedelta(days=2)).isoformat()
    if kind == "nan":
        p["properties"]["timeseries"][5]["data"]["instant"]["details"]["relative_humidity"] = float(
            "nan"
        )
    if kind == "valid":
        r = weather.validate(p, "dhaka", now)
        assert r.precipitation_mm == 24
        assert datetime.fromisoformat(r.forecast_end) - datetime.fromisoformat(
            r.forecast_start
        ) == timedelta(hours=24)
    else:
        with pytest.raises((ValueError, KeyError)):
            weather.validate(p, "dhaka", now)


def test_calendar_extrema_exclude_the_next_midnight_sample():
    now = datetime(2026, 11, 18, 17, tzinfo=UTC)
    start = now + timedelta(hours=1)
    forecast = payload(now)
    rows = forecast["properties"]["timeseries"]
    rows[25]["data"]["instant"]["details"] = {"air_temperature": 15, "relative_humidity": 99}
    rows[26]["data"]["instant"]["details"] = {"air_temperature": 20, "relative_humidity": 75}
    del rows[26]["data"]["next_1_hours"]

    result = weather.validate(forecast, "dhaka", now, start_override=start)

    assert result.calendar_day == "2026-11-19"
    day, partial = result.periods
    assert day.complete
    assert (day.start, day.end) == (start.isoformat(), rows[25]["time"])
    assert day.precipitation_mm == 24
    assert (result.temperature_min_c, result.temperature_max_c) == (25, 25)
    assert (result.humidity_min_pct, result.humidity_max_pct) == (80, 80)
    assert not partial.complete
    assert (partial.start, partial.end) == (rows[25]["time"], rows[26]["time"])
    assert partial.precipitation_mm == 1
    assert (partial.temperature_min_c, partial.temperature_max_c) == (15, 20)
    assert (partial.humidity_min_pct, partial.humidity_max_pct) == (75, 99)


def test_consent_placeholder_and_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("MET_TERMS_ACCEPTED", "true")
    monkeypatch.setenv("MET_CONTACT", "YOUR_EMAIL_ADDRESS")
    assert not weather.configured()
    assert asyncio.run(weather.forecast("dhaka")).status == "disabled"
    # This identifying value is used only with MockTransport, never sent to MET.
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    original = httpx.AsyncClient
    calls = []
    now = datetime.now(UTC)

    def handler(request):
        calls.append(request)
        assert "FosholSathi" in request.headers["User-Agent"]
        return httpx.Response(
            200,
            json=payload(now),
            headers={
                "Expires": format_datetime(now + timedelta(hours=4)),
                "Last-Modified": format_datetime(now),
            },
        )

    monkeypatch.setattr(
        weather.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )

    async def run():
        assert (await weather.forecast("dhaka")).status == "available"
        assert (await weather.forecast("dhaka")).status == "available"

    asyncio.run(run())
    assert len(calls) == 1


def test_no_symptoms_climate_retrieval():
    from fastapi.testclient import TestClient

    from services.api.main import Settings, create_app

    with TestClient(create_app(Settings())) as c:
        assert (
            c.post("/api/v1/analyze", data={"crop": "tomato", "symptoms": "[]"}).status_code == 422
        )
        for district in ["dhaka", "rajshahi"]:
            body = c.post(
                "/api/v1/analyze",
                data={"crop": "tomato", "symptoms": "[]", "district_id": district},
            ).json()
            assert body["advice"][0]["id"] == "soil-moisture"
            assert body["observations"] == []


@pytest.mark.parametrize("amount", [0, 5, None])
def test_primary_climate_context_without_symptoms(amount):
    from services.api.advisory import advise
    from services.api.main import Settings
    from services.api.schemas import Input, Weather

    w = (
        Weather(status="unavailable")
        if amount is None
        else Weather(status="available", precipitation_mm=amount)
    )
    data = Input(crop="tomato", district_id="rajshahi", symptoms=[])
    _, cards, sources, _ = asyncio.run(advise(data, Settings(), w))
    assert cards[0]["id"] == ("drainage" if amount else "soil-moisture")
    assert all(set(c["source_ids"]) <= {s["id"] for s in sources} for c in cards)
    data.symptoms = ["waterlogged"]
    assert asyncio.run(advise(data, Settings(), w))[1][0]["id"] == "drainage"


@pytest.mark.parametrize("kind", ["403", "429", "oversized", "malformed", "timeout"])
def test_provider_failure_cooldown(monkeypatch, tmp_path, kind):
    monkeypatch.setenv("MET_TERMS_ACCEPTED", "true")
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    original = httpx.AsyncClient
    calls = []

    def handler(request):
        calls.append(request)
        if kind == "timeout":
            raise httpx.ReadTimeout("test")
        if kind in {"403", "429"}:
            return httpx.Response(int(kind), headers={"Retry-After": "20000"})
        return httpx.Response(200, content=b"x" * (524289 if kind == "oversized" else 3))

    monkeypatch.setattr(
        weather.httpx,
        "AsyncClient",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )

    async def run():
        assert (await weather.forecast("dhaka")).status == "unavailable"
        assert (await weather.forecast("dhaka")).status == "unavailable"

    asyncio.run(run())
    assert len(calls) == 1
