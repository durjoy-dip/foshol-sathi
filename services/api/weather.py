"""MET Norway backend proxy. Persistent minimum-three-hour cache; explicit consent."""

import asyncio
import itertools
import json
import logging
import math
import os
import re
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from services.api.schemas import DISTRICTS, ForecastPeriod, Weather

log = logging.getLogger(__name__)
CACHE_DIR = Path(__file__).resolve().parents[2] / "data/private/met-cache"
_lock = asyncio.Lock()
_cache = {}  # retained for test compatibility; disk cache survives app restarts


def configured():
    contact = os.getenv("MET_CONTACT", "").strip()
    valid = bool(
        re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", contact)
        or re.fullmatch(r"https://[^\s]+", contact)
    )
    return (
        os.getenv("MET_TERMS_ACCEPTED") == "true"
        and valid
        and not any(
            x in contact.lower() for x in ["example.", "localhost", "your-email", "placeholder"]
        )
    )


def timestamp(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() != timedelta(0):
        raise ValueError("expected_utc")
    return t


def validate(payload, district_id, now, start_override=None):
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    coords = payload["geometry"]["coordinates"]
    _, lat, lon = DISTRICTS[district_id]
    if (
        len(coords) < 2
        or any(not number(v) for v in coords[:2])
        or abs(coords[0] - lon) > 0.01
        or abs(coords[1] - lat) > 0.01
    ):
        raise ValueError("coordinates")
    props = payload["properties"]
    meta = props["meta"]
    updated = timestamp(meta["updated_at"])
    if not timedelta(minutes=-10) <= now - updated <= timedelta(hours=12):
        raise ValueError("stale")
    units = meta["units"]
    if any(
        units.get(k) != v
        for k, v in {
            "air_temperature": "celsius",
            "relative_humidity": "%",
            "precipitation_amount": "mm",
        }.items()
    ):
        raise ValueError("units")
    start = start_override or now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    rows = props["timeseries"]
    times = [timestamp(r["time"]) for r in rows]
    if any(b <= a for a, b in itertools.pairwise(times)):
        raise ValueError("sequence")
    lookup = dict(zip(times, rows))
    periods = []
    for day in range(3):
        requested = start + timedelta(days=day)
        limit = requested + timedelta(days=1)
        available = [t for t in times if requested <= t < limit]
        if not available:
            break
        cursor = available[0]
        actual_start = cursor
        rain = []
        temps = []
        humidity = []
        while cursor in lookup:
            details = lookup[cursor]["data"].get("instant", {}).get("details", {})
            for key, values, low, high in [
                ("air_temperature", temps, -90, 65),
                ("relative_humidity", humidity, 0, 100),
            ]:
                value = details.get(key)
                if value is not None:
                    if not number(value) or not low <= value <= high:
                        raise ValueError("instant")
                    values.append(value)
            if cursor >= limit:
                break
            data = lookup[cursor]["data"]
            step = None
            for hours in [1, 6]:
                detail = data.get(f"next_{hours}_hours", {}).get("details", {})
                if "precipitation_amount" in detail and cursor + timedelta(hours=hours) <= limit:
                    value = detail["precipitation_amount"]
                    if not number(value) or value < 0:
                        raise ValueError("rain")
                    step = hours
                    rain.append(value)
                    break
            if step is None:
                break
            cursor += timedelta(hours=step)
        if not rain:
            break
        periods.append(
            ForecastPeriod(
                start=actual_start.isoformat(),
                end=cursor.isoformat(),
                complete=actual_start == requested and cursor == limit,
                precipitation_mm=round(sum(rain), 2),
                temperature_min_c=min(temps) if temps else None,
                temperature_max_c=max(temps) if temps else None,
                humidity_min_pct=min(humidity) if humidity else None,
                humidity_max_pct=max(humidity) if humidity else None,
            )
        )
    if not periods:
        raise ValueError("no_coverage")
    first = periods[0]
    return Weather(
        status="available",
        periods=periods,
        updated_at=updated.isoformat(),
        retrieved_at=now.isoformat(),
        forecast_start=first.start,
        forecast_end=first.end,
        precipitation_mm=first.precipitation_mm,
        temperature_min_c=first.temperature_min_c,
        temperature_max_c=first.temperature_max_c,
        humidity_min_pct=first.humidity_min_pct,
        humidity_max_pct=first.humidity_max_pct,
        calendar_day=start.astimezone(ZoneInfo("Asia/Dhaka")).date().isoformat()
        if start_override
        else None,
        source_url="https://api.met.no/weatherapi/locationforecast/2.0/",
        note_bn="জেলার নির্দিষ্ট স্থানের আনুমানিক পূর্বাভাস; আপনার জমিতে মাপা আবহাওয়া নয়। আংশিক তথ্যের সময়কাল আলাদা করে দেখানো হয়েছে।",
    )


async def forecast(district_id, calendar_day=None):
    if not configured():
        return Weather(status="disabled")
    if district_id not in DISTRICTS:
        return Weather(status="unavailable")
    async with _lock:
        now = datetime.now(UTC)
        start_override = None
        if calendar_day == "tomorrow":
            local = now.astimezone(ZoneInfo("Asia/Dhaka"))
            start_override = (
                local.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            ).astimezone(UTC)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        backoff_path = CACHE_DIR / "provider-backoff.json"
        try:
            backoff = json.loads(backoff_path.read_text())
        except (OSError, ValueError):
            backoff = {}
        if backoff.get("blocked") or now.timestamp() < backoff.get("until", 0):
            return Weather(status="unavailable")
        path = CACHE_DIR / (district_id + ".json")
        try:
            cached = json.loads(path.read_text())
        except (OSError, ValueError):
            cached = {}
        if cached.get("blocked"):
            return Weather(status="unavailable")
        if now.timestamp() < cached.get("next_request", 0):
            try:
                result = validate(cached["payload"], district_id, now, start_override)
                result.retrieved_at = cached["retrieved_at"]
                result.expires_at = cached.get("expires_at")
                return result
            except (KeyError, ValueError, TypeError):
                return Weather(status="unavailable")
        # Persist a cooldown BEFORE networking, including failures/restarts.
        cached["next_request"] = now.timestamp() + 10800
        path.write_text(json.dumps(cached))
        headers = {
            "User-Agent": "FosholSathi/0.7 (" + os.environ["MET_CONTACT"].strip() + ")",
            "Accept-Encoding": "gzip, deflate",
        }
        if cached.get("last_modified"):
            headers["If-Modified-Since"] = cached["last_modified"]
        try:
            async with asyncio.timeout(12):
                async with (
                    httpx.AsyncClient(timeout=8, trust_env=False, follow_redirects=True) as client,
                    client.stream(
                        "GET",
                        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
                        params={
                            "lat": f"{DISTRICTS[district_id][1]:.4f}",
                            "lon": f"{DISTRICTS[district_id][2]:.4f}",
                        },
                        headers=headers,
                    ) as response,
                ):
                    cached["http_status"] = response.status_code
                    if response.status_code == 403:
                        cached["blocked"] = True
                        backoff_path.write_text(json.dumps({"blocked": True}))
                    if response.status_code == 429:
                        retry = response.headers.get("Retry-After", "")
                        try:
                            until = (
                                now.timestamp() + int(retry)
                                if retry.isdigit()
                                else parsedate_to_datetime(retry).timestamp()
                            )
                            cached["next_request"] = max(cached["next_request"], until)
                        except (ValueError, TypeError, OverflowError):
                            pass
                        backoff_path.write_text(json.dumps({"until": cached["next_request"]}))
                    if response.status_code not in {200, 203, 304}:
                        response.raise_for_status()
                        raise ValueError("status")
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        raw.extend(chunk)
                        if len(raw) > 524288:
                            raise ValueError("size")
                    expiry = response.headers.get("Expires")
                    if expiry:
                        expires = parsedate_to_datetime(expiry)
                        if expires.tzinfo is None:
                            raise ValueError("expiry")
                        cached["next_request"] = max(cached["next_request"], expires.timestamp())
                        cached["expires_at"] = expires.isoformat()
                    if response.status_code != 304:
                        cached["payload"] = json.loads(raw)
                        cached["last_modified"] = response.headers.get("Last-Modified")
                    if response.status_code == 203:
                        log.warning("weather_provider_deprecated")
            result = validate(cached["payload"], district_id, now, start_override)
            cached.pop("last_error", None)
            cached["retrieved_at"] = now.isoformat()
            path.write_text(json.dumps(cached))
            result.expires_at = cached.get("expires_at")
            return result
        except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, OSError) as exc:
            cached["last_error"] = type(exc).__name__
            # A transport failure did not yield a usable HTTP forecast. Avoid the
            # previous three-hour outage, but never override provider Expires or
            # HTTP refusal cooldowns. No immediate automatic retry is scheduled.
            if isinstance(exc, (httpx.TransportError, TimeoutError)):
                provider_expiry = 0
                if cached.get("expires_at"):
                    provider_expiry = datetime.fromisoformat(cached["expires_at"]).timestamp()
                cached["next_request"] = max(now.timestamp() + 60, provider_expiry)
            path.write_text(json.dumps(cached))
            log.warning("met_forecast_unavailable code=%s", type(exc).__name__)
            return Weather(status="unavailable")
