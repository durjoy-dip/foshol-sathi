"""Structural fixtures only; real district results live under reports/phase91a."""
import asyncio
import json
from datetime import UTC, datetime

import httpx
import pytest

from services.api import weather
from tests.test_weather import payload


@pytest.mark.parametrize("district", list(weather.DISTRICTS))
def test_each_registry_point_uses_own_forecast(district):
    now = datetime.now(UTC)
    result = weather.validate(payload(now, district), district, now)
    assert result.status == "available"
    assert result.precipitation_mm == 24
    if district != "dhaka":
        with pytest.raises(ValueError, match="coordinates"):
            weather.validate(payload(now, "dhaka"), district, now)


@pytest.mark.parametrize("status", [403, 429])
def test_provider_refusal_blocks_other_districts(monkeypatch, tmp_path, status):
    monkeypatch.setenv("MET_TERMS_ACCEPTED", "true")
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    original = httpx.AsyncClient
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers={"Retry-After": "20000"})

    monkeypatch.setattr(weather.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handler), **kw))

    async def run():
        assert (await weather.forecast("feni")).status == "unavailable"
        assert (await weather.forecast("khagrachhari")).status == "unavailable"

    asyncio.run(run())
    assert len(calls) == 1
    cached = json.loads((tmp_path / "feni.json").read_text())
    assert cached["http_status"] == status
    assert cached["last_error"] == "HTTPStatusError"


def test_transport_retry_is_bounded_without_immediate_retry(monkeypatch, tmp_path):
    monkeypatch.setenv("MET_TERMS_ACCEPTED", "true")
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    original = httpx.AsyncClient
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ConnectTimeout("fixture")

    monkeypatch.setattr(weather.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handler), **kw))

    async def run():
        await weather.forecast("feni")
        await weather.forecast("feni")

    asyncio.run(run())
    cached = json.loads((tmp_path / "feni.json").read_text())
    assert len(calls) == 1
    assert 50 <= cached["next_request"] - datetime.now(UTC).timestamp() <= 60
