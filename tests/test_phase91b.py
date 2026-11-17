"""Content/applicability contracts, not agricultural expert validation."""

import asyncio
import hashlib
from pathlib import Path

import httpx
import pytest

from services.api.field_reference import (
    HealthRequest,
    health_options,
    health_response,
    load,
    regional_calendar,
)
from services.api.main import Settings, create_app
from services.api.registry import CROPS, DISTRICTS


@pytest.mark.parametrize("crop,stage", [(c, s) for c in CROPS for s in CROPS[c]["stages"]])
def test_every_exposed_health_option(crop, stage):
    options = health_options(crop, stage)
    assert options
    for option in options:
        result = health_response(
            HealthRequest(crop=crop, growth_stage=stage, symptoms=[option["id"]])
        )
        assert result["diagnosis"] is None and result["mode"] == "source_lookup"
        assert len(result["guidance"]) == 1
        assert result["guidance"][0]["crop"] == crop
        assert all(option[k] for k in ["observe_bn", "action_bn", "escalation_bn", "review_status"])
        assert set(option["source_ids"]) == {s["id"] for s in result["sources"]}
    multiple = [r["id"] for r in options if r["id"] != "unsure"]
    assert len(
        health_response(HealthRequest(crop=crop, growth_stage=stage, symptoms=multiple))["guidance"]
    ) == len(multiple)


@pytest.mark.parametrize("crop", list(CROPS))
@pytest.mark.parametrize("district", list(DISTRICTS))
def test_every_calendar_mapping(crop, district):
    result = regional_calendar(crop, district)
    if result["calendar"]:
        assert district in result["calendar"]["district_ids"]
        assert result["calendar"]["crop"] == crop
        assert result["calendar"]["source_url"].startswith(
            "https://www.bamis.gov.bd/res/public/calendars/"
        )
        assert result["calendar"]["period_bn"] and result["calendar"]["stages_bn"]
    else:
        assert result["status"] == "unsupported"


def test_crop_specific_calendar_boundaries():
    assert regional_calendar("tomato", "kishoreganj")["calendar"]["region_bn"] == "ঢাকা"
    assert regional_calendar("potato", "kishoreganj")["status"] == "unsupported"
    assert regional_calendar("aman", "kishoreganj")["status"] == "unsupported"
    assert (
        regional_calendar("tomato", "rajshahi")["calendar"]["period_bn"] == "রবি মৌসুম: নভেম্বর–এপ্রিল"
    )
    assert regional_calendar("aman", "rangpur")["calendar"]["period_bn"] == "জুন–অক্টোবর"
    assert regional_calendar("potato", "feni")["calendar"] is None


def test_health_does_not_fetch_weather(monkeypatch):
    async def forbidden(*a, **kw):
        raise AssertionError("health must not call weather")

    monkeypatch.setattr("services.api.weather.forecast", forbidden)

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(Settings())), base_url="http://test"
        ) as client:
            r = await client.post(
                "/api/v1/crop-health",
                json={"crop": "aman", "growth_stage": "flowering", "symptoms": ["waterlogged"]},
            )
            assert r.status_code == 200
            assert "পানির ঘাটতি" in r.json()["stage_note_bn"]
            for data in [
                {"crop": "potato", "growth_stage": "seedling", "symptoms": ["rough-tuber"]},
                {"crop": "aman", "growth_stage": "seedling", "symptoms": ["grain-balls"]},
                {"crop": "tomato", "symptoms": ["spots", "spots"]},
                {"crop": "tomato", "symptoms": ["unsure", "spots"]},
                {"crop": "potato", "symptoms": []},
                {"crop": "potato", "district_id": "dhaka", "symptoms": ["waterlogged"]},
            ]:
                assert (await client.post("/api/v1/crop-health", json=data)).status_code == 422

    asyncio.run(run())


def test_reference_photos_and_sources():
    records = load("disease_library.json")
    assert len(records) == 9
    sources = {s["id"] for s in load("health_guidance.json")["sources"]}
    for crop in CROPS:
        assert sum(r["crop"] == crop for r in records) == 3
    for r in records:
        im = r["image"]
        p = Path("apps/web/src/assets/reference") / im["file"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == im["sha256"]
        assert (
            im["author"]
            and im["alt_bn"]
            and im["licence_url"].startswith("https://creativecommons.org/")
        )
        assert set(r["source_ids"]) <= sources
        assert r["name_en"] and r["name_bn"] and r["review_status"]
