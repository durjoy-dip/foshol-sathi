"""Optional forecast context; never a disease prediction."""

import math
import time
from datetime import UTC, datetime

import httpx

from services.api.schemas import DISTRICTS, Weather

_cache: dict[str, tuple[float, Weather]] = {}


async def forecast(district_id):
    if not district_id:
        return Weather(status="no_location")
    if district_id not in DISTRICTS:
        return Weather(status="unavailable")
    cached = _cache.get(district_id)
    if cached and time.monotonic() - cached[0] < 1800:
        return cached[1]
    _, latitude, longitude = DISTRICTS[district_id]
    try:
        async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
            response = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "hourly": "precipitation",
                    "forecast_hours": 24,
                    "timezone": "Asia/Dhaka",
                },
            )
            response.raise_for_status()
        if len(response.content) > 65536:
            raise ValueError("Forecast response too large")
        payload = response.json()
        dates, rain = payload["hourly"]["time"], payload["hourly"]["precipitation"]
        if (
            len(dates) != 24
            or len(rain) != 24
            or any(
                isinstance(v, bool)
                or not isinstance(v, (int, float))
                or not math.isfinite(v)
                or v < 0
                for v in rain
            )
            or payload.get("hourly_units", {}).get("precipitation") != "mm"
            or payload.get("timezone") != "Asia/Dhaka"
        ):
            raise ValueError("Invalid forecast")
        start = datetime.fromisoformat(dates[0] + "+06:00")
        end = datetime.fromisoformat(dates[-1] + "+06:00")
        now = datetime.now(UTC)
        if (
            not -2 * 3600 <= (start - now).total_seconds() <= 2 * 3600
            or (end - start).total_seconds() != 23 * 3600
        ):
            raise ValueError("Forecast is stale or malformed")
        amount = sum(rain)
        note = "এটি জেলার আনুমানিক পূর্বাভাস, আপনার মাঠের সরাসরি পর্যবেক্ষণ নয়।"
        if amount > 0:
            note += " বৃষ্টির পূর্বাভাস আছে; জমিতে পানি জমছে কি না দেখুন এবং নিষ্কাশনের পথ পরিষ্কার রাখুন।"
        else:
            note += " এই পূর্বাভাসে বৃষ্টি ধরা পড়েনি; স্থানীয় আবহাওয়া বদলাতে পারে।"
        result = Weather(
            status="available",
            retrieved_at=now.isoformat(),
            forecast_start=start.isoformat(),
            forecast_end=end.isoformat(),
            precipitation_mm=round(amount, 2),
            note_bn=note,
            source_url="https://open-meteo.com/",
            advice_source_ids=["bamis-tomato"] if amount > 0 else [],
        )
        _cache[district_id] = (time.monotonic(), result)
        return result
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return Weather(status="unavailable")
