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

import httpx

from services.api.schemas import DISTRICTS, Weather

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


def validate(payload, district_id, now):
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
    start = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    rows = props["timeseries"]
    times = [timestamp(r["time"]) for r in rows]
    if any(b <= a for a, b in itertools.pairwise(times)):
        raise ValueError("sequence")
    lookup = dict(zip(times, rows))
    selected = [lookup[start + timedelta(hours=i)] for i in range(25)]
    rain = []
    temps = []
    humidity = []
    for i, row in enumerate(selected):
        instant = row["data"]["instant"]["details"]
        t = instant["air_temperature"]
        h = instant["relative_humidity"]
        if not number(t) or not -90 <= t <= 65 or not number(h) or not 0 <= h <= 100:
            raise ValueError("instant")
        temps.append(t)
        humidity.append(h)
        if i < 24:
            v = row["data"]["next_1_hours"]["details"]["precipitation_amount"]
            if not number(v) or v < 0:
                raise ValueError("rain")
            rain.append(v)
    return Weather(
        status="available",
        updated_at=updated.isoformat(),
        retrieved_at=now.isoformat(),
        forecast_start=start.isoformat(),
        forecast_end=(start + timedelta(hours=24)).isoformat(),
        precipitation_mm=round(sum(rain), 2),
        temperature_min_c=min(temps),
        temperature_max_c=max(temps),
        humidity_min_pct=min(humidity),
        humidity_max_pct=max(humidity),
        source_url="https://api.met.no/weatherapi/locationforecast/2.0/",
        note_bn="জেলার শহর এলাকার আনুমানিক পূর্বাভাস; আপনার মাঠের মাপ নয়। তাপমাত্রা ও আর্দ্রতা থেকে রোগ বা সেচের প্রয়োজন নির্ণয় করা হয়নি।",
    )


async def forecast(district_id):
    if not configured():
        return Weather(status="disabled")
    if district_id not in DISTRICTS:
        return Weather(status="unavailable")
    async with _lock:
        now = datetime.now(UTC)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = CACHE_DIR / (district_id + ".json")
        try:
            cached = json.loads(path.read_text())
        except (OSError, ValueError):
            cached = {}
        if cached.get("blocked"):
            return Weather(status="unavailable")
        if now.timestamp() < cached.get("next_request", 0):
            try:
                result = validate(cached["payload"], district_id, now)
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
            async with asyncio.timeout(6):
                async with (
                    httpx.AsyncClient(timeout=3, trust_env=False, follow_redirects=True) as client,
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
                    if response.status_code == 403:
                        cached["blocked"] = True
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
            result = validate(cached["payload"], district_id, now)
            cached["retrieved_at"] = now.isoformat()
            path.write_text(json.dumps(cached))
            result.expires_at = cached.get("expires_at")
            return result
        except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, OSError):
            path.write_text(json.dumps(cached))
            log.warning("met_forecast_unavailable")
            return Weather(status="unavailable")
