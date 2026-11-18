import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from test_weather import payload

from services.api import weather
from services.api.advisory import advise
from services.api.assistant import ChatInput, answer
from services.api.main import Settings, create_app
from services.api.registry import CROPS
from services.api.schemas import ForecastPeriod, Input, Weather


@pytest.mark.parametrize("condition", ["rain", "dry", "unknown"])
@pytest.mark.parametrize(
    "crop,stage",
    [
        (crop, stage)
        for crop in CROPS
        for stage in ["unknown", "vegetative", "tuber" if crop == "potato" else "flowering"]
    ],
)
def test_crop_matrix(crop, condition, stage):
    w = (
        Weather(status="unavailable")
        if condition == "unknown"
        else Weather(status="available", precipitation_mm=4 if condition == "rain" else 0)
    )
    d = Input(crop=crop, district_id="dhaka", growth_stage=stage, symptoms=[])
    _, cards, sources, _ = asyncio.run(advise(d, Settings(), w))
    assert cards and all(c.get("crop", "tomato") == crop for c in cards)
    assert all(set(c["source_ids"]) <= {s["id"] for s in sources} for c in cards)
    if crop == "aman":
        assert all("টমেটো গাছ জলাবদ্ধতা" not in c["text_bn"] for c in cards)


def test_stage_specific_retrieval():
    async def run(stage):
        return (
            await advise(
                Input(crop="aman", growth_stage=stage, district_id="dhaka", symptoms=[]),
                Settings(),
                Weather(status="unavailable"),
            )
        )[1]

    assert "aman-flower" not in [c["id"] for c in asyncio.run(run("vegetative"))]
    assert "aman-flower" in [c["id"] for c in asyncio.run(run("flowering"))]


def test_registry_and_calendar_contract():
    with TestClient(create_app(Settings())) as c:
        o = c.get("/api/v1/options").json()
        assert len(o["districts"]) == 64 and len(o["crops"]) == 3
        for crop in CROPS:
            b = c.get("/api/v1/calendar/" + crop).json()
            assert b["id"] == crop and "ঢাকা" in b["calendar_scope"]
            r = c.post(
                "/api/v1/analyze", data={"crop": crop, "district_id": "sylhet", "symptoms": "[]"}
            )
            assert r.status_code == 200
            assert r.json()["crop"] == crop
        assert (
            c.post(
                "/api/v1/analyze",
                data={
                    "crop": "aman",
                    "district_id": "dhaka",
                    "growth_stage": "tuber",
                    "symptoms": "[]",
                },
            ).status_code
            == 422
        )


def test_soil_reply_regression_and_scope_reset():
    d = ChatInput(question="টমেটো গাছে কখন পানি দেব?", district_id="dhaka")
    a = asyncio.run(answer(d, Settings()))
    assert a.clarification_bn
    b = asyncio.run(
        answer(
            ChatInput(
                question="মাটি এখন শুকনো",
                district_id="dhaka",
                context=a.context,
                history=[d.question],
            ),
            Settings(),
        )
    )
    assert (
        b.context.soil_moisture == "dry"
        and b.clarification_bn is None
        and "শুকনো বলেছেন" in b.answer_bn
    )
    for crop, district in [("potato", "dhaka"), ("tomato", "rajshahi")]:
        r = asyncio.run(
            answer(
                ChatInput(
                    question="সেচ কখন দেব",
                    crop=crop,
                    district_id=district,
                    context=b.context,
                    history=[d.question],
                ),
                Settings(),
            )
        )
        assert r.context.soil_moisture == "unknown" and r.clarification_bn


def test_tomorrow_uses_calendar_day(monkeypatch):
    fetch = AsyncMock(return_value=Weather(status="unavailable"))
    monkeypatch.setattr(weather, "forecast", fetch)
    asyncio.run(
        answer(
            ChatInput(crop="tomato", question="আগামীকাল বৃষ্টি হলে কী করব?", district_id="dhaka"),
            Settings(weather_enabled=True),
        )
    )
    fetch.assert_awaited_once_with("dhaka", calendar_day="tomorrow")


def test_mixed_resolution_and_missing_periods():
    now = datetime.now(UTC)
    p = payload(now)
    start = now.replace(minute=0, second=0, microsecond=0)
    rows = p["properties"]["timeseries"]
    base = rows[0]
    import copy

    for i in range(27, 49):
        r = copy.deepcopy(base)
        r["time"] = (start + timedelta(hours=i)).isoformat()
        rows.append(r)
    for i in range(54, 85, 6):
        r = copy.deepcopy(base)
        r["time"] = (start + timedelta(hours=i)).isoformat()
        r["data"].pop("next_1_hours")
        r["data"]["next_6_hours"] = {"details": {"precipitation_amount": 6}}
        rows.append(r)
    w = weather.validate(p, "dhaka", now)
    assert len(w.periods) == 3 and w.periods[0].precipitation_mm == 24
    assert all(
        datetime.fromisoformat(a.end) <= datetime.fromisoformat(b.start)
        for a, b in zip(w.periods, w.periods[1:])
    )
    assert not w.periods[-1].complete
    assert [p.precipitation_mm for p in w.periods] == [24, 24, 18]


def test_calendar_interval_and_unknown_instant_values():
    now = datetime.now(UTC)
    p = payload(now)
    rows = p["properties"]["timeseries"]
    start = datetime.fromisoformat(rows[1]["time"])
    for row in rows:
        row["data"]["instant"]["details"] = {}
    w = weather.validate(p, "dhaka", now, start_override=start)
    assert w.periods[0].start == start.isoformat()
    assert w.temperature_min_c is None and w.humidity_max_pct is None
    assert w.calendar_day is not None


@pytest.mark.parametrize("crop", ["aman", "potato"])
def test_weather_and_reported_water_change_applicability(crop):
    async def run(rain, symptoms):
        return (
            await advise(
                Input(crop=crop, district_id="dhaka", symptoms=symptoms),
                Settings(),
                Weather(status="available", precipitation_mm=rain),
            )
        )[1]

    dry = asyncio.run(run(0, []))
    wet = asyncio.run(run(5, []))
    reported = asyncio.run(run(0, ["waterlogged"]))
    key = "aman-water" if crop == "aman" else "potato-moisture"
    assert next(c for c in dry if c["id"] == key)["group"] == "watch"
    assert next(c for c in wet if c["id"] == key)["group"] == "prepare"
    action = next(c for c in reported if c["id"] == key)
    assert action["group"] == "now" and "পানি জমার কথা" in action["applicability_bn"]


@pytest.mark.parametrize("crop", ["aman", "potato"])
def test_crop_assistant_records(crop):
    r = asyncio.run(
        answer(ChatInput(question="সেচ কখন দেব", crop=crop, district_id="dhaka"), Settings())
    )
    assert r.status == "answered" and all(a.crop == crop for a in r.advice)
    assert all(s.id == "bamis-" + crop for s in r.sources)
    r = asyncio.run(
        answer(ChatInput(question="রোগ হয়েছে কী করব", crop=crop, district_id="dhaka"), Settings())
    )
    assert r.status == "unsupported" and r.unsupported_kind == "agricultural"


def test_unrelated_is_distinct_from_unsupported_agriculture():
    for question, kind in [("ক্রিকেট নিয়ে বলুন", "unrelated"), ("বেগুন চাষের সেচ", "agricultural")]:
        r = asyncio.run(answer(ChatInput(question=question, district_id="dhaka"), Settings()))
        assert r.status == "unsupported" and r.unsupported_kind == kind
        assert not r.advice and not r.sources


@pytest.mark.parametrize("crop", ["tomato", "aman", "potato"])
def test_later_rain_prepares_without_changing_tomorrow_answer(crop):
    w = Weather(
        status="available",
        calendar_day=weather.tomorrow_date().isoformat(),
        precipitation_mm=0,
        periods=[
            ForecastPeriod(
                start="2026-11-16T18:00:00Z",
                end="2026-11-17T18:00:00Z",
                complete=True,
                precipitation_mm=3,
            ),
        ],
    )
    _, cards, _, _ = asyncio.run(
        advise(
            Input(crop=crop, district_id="dhaka", symptoms=[]),
            Settings(),
            w,
        )
    )
    assert any(c["group"] == "prepare" for c in cards)
    if crop == "potato":
        assert "potato-rain" in [c["id"] for c in cards]
    # A calendar-day answer uses that first day's amount, not a later day's rain.
    r = asyncio.run(
        answer(
            ChatInput(question="আগামীকাল বৃষ্টি হবে?", crop=crop, district_id="dhaka"),
            Settings(),
            weather_override=w,
        )
    )
    if crop == "tomato":
        assert [c.id for c in r.advice] == ["soil-moisture"]
    if crop == "potato":
        assert all(c.id != "potato-rain" for c in r.advice)
