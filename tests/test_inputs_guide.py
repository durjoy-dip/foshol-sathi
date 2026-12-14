"""Reference scope, evidence boundaries, weather decisions and media integrity."""

import hashlib
import json
import re
from itertools import product
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from services.api import weather
from services.api.admission import BODY_LIMIT, CLIENT_LIMIT
from services.api.field_reference import load
from services.api.inputs_guide import GUIDE
from services.api.main import Settings, create_app
from services.api.registry import CROPS
from services.api.schemas import ForecastPeriod, Weather

PATH = "/api/v1/inputs/guide"
BASE = {"crop": "tomato", "mode": "fertilizer", "growth_stage": "vegetative"}
STAGES = [
    (crop, stage)
    for crop in CROPS
    for stage in ["seedling", "vegetative", "tuber" if crop == "potato" else "flowering", "harvest"]
]
ISSUES = ["spots", "curling", "pests", "waterlogged"]


def assert_safe(body):
    assert body["prescription_issued"] is False and body["diagnosis"] is None
    assert "সার কোনো রোগের ওষুধ নয়" in body["safety_bn"]
    assert "অতিরিক্ত ইউরিয়া" in body["safety_bn"]
    assert "স্বাধীন কৃষি বিশেষজ্ঞের চূড়ান্ত পর্যালোচনা বাকি" in body["review_status"]
    assert not re.search(
        r"মিলিলিটার|মিলি\s*[/ল]|\bml\b|\d\s*গ্রাম", json.dumps(body, ensure_ascii=False), re.IGNORECASE
    )
    for source in body["sources"]:
        assert source["url"].startswith("https://") and source["title"] and source["scope_bn"]


@pytest.mark.parametrize("crop,stage", STAGES)
def test_crop_options_and_seasonal_reference(crop, stage):
    with TestClient(create_app(Settings())) as client:
        options = client.get("/api/v1/inputs/options", params={"crop": crop}).json()
        assert list(options["stages"]) == [s for c, s in STAGES if c == crop]
        assert list(options["issues"]) == ISSUES
        result = client.post(PATH, json={**BASE, "crop": crop, "growth_stage": stage}).json()
    assert_safe(result)
    assert result["stage_bn"] == options["stages"][stage]
    assert result["ipm_steps"] == [] and result["issue_bn"] is None
    assert "barc-" + crop in {s["id"] for s in result["sources"]}
    f = result["fertilizer"]
    assert f["placement_bn"] and f["timing_bn"]
    assert "SRDI" in f["disclaimer_bn"] and "SAAO" in f["disclaimer_bn"]
    if stage == "harvest" or (crop == "aman" and stage == "flowering"):
        assert f["products_bn"] == [] and f["reference"] is None
        return
    t = f["reference"]
    assert t["unit"] == "kg nutrient/ha" and "ফলন লক্ষ্য" in t["scope_bn"]
    assert len(t["classes_bn"]) == 4
    values = {n["symbol"]: n["ranges"] for n in t["nutrients"]}
    assert values["Zn"][0] is None
    assert (
        values["N"]
        == {
            "tomato": ["0–40", "41–80", "81–120", "121–160"],
            "aman": ["0–24", "25–48", "49–72", "73–96"],
            "potato": ["0–45", "46–90", "91–135", "136–180"],
        }[crop]
    )
    assert all(len(r) == 4 for r in values.values())
    assert len(values) == (5 if crop == "aman" else 7)


@pytest.mark.parametrize("crop,issue", list(product(CROPS, ISSUES)))
def test_ipm_field_action_and_four_steps(crop, issue):
    with TestClient(create_app(Settings())) as client:
        result = client.post(
            PATH, json={**BASE, "crop": crop, "mode": "ipm", "issue_id": issue}
        ).json()
    assert_safe(result)
    steps = result["ipm_steps"]
    assert result["fertilizer"] is None and len(steps) == 4
    assert "১৬১২৩" in steps[1]["text_bn"] and "SAAO" in steps[1]["text_bn"]
    assert all(k in steps[3]["text_bn"] for k in ["DAE", "PPE", "PHI", "বৃষ্টির", "মৌমাছি"])
    if issue == "waterlogged":
        assert {"aman": "সব পানি বের করবেন না", "tomato": "নালা", "potato": "নিষ্কাশন"}[crop] in steps[0][
            "text_bn"
        ]


@pytest.mark.parametrize("mode", ["ipm", "fertilizer"])
@pytest.mark.parametrize("rain", [0, 2.5, None])
def test_weather_uses_later_period_and_keeps_actions(monkeypatch, mode, rain):
    forecast = AsyncMock(
        return_value=Weather(
            status="available",
            precipitation_mm=0,
            periods=[
                ForecastPeriod(
                    start="2026-12-15T00:00:00Z",
                    end="2026-12-15T06:00:00Z",
                    complete=False,
                    precipitation_mm=rain,
                )
            ],
        )
    )
    monkeypatch.setattr(weather, "forecast", forecast)
    data = {**BASE, "mode": mode, "district_id": "dhaka"}
    if mode == "ipm":
        data["issue_id"] = "waterlogged"
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        result = client.post(PATH, json=data).json()
    forecast.assert_awaited_once_with("dhaka")
    assert_safe(result)
    assert result["weather_warning_bn"] == (GUIDE["rain_warning_bn"] if rain else None)
    assert ("rain" in {s["id"] for s in result["sources"]}) == bool(rain)
    if mode == "ipm":
        assert "নালা" in result["ipm_steps"][0]["text_bn"]


@pytest.mark.parametrize(
    "enabled,district,status",
    [(False, "dhaka", "disabled"), (True, None, "no_location"), (True, "dhaka", "unavailable")],
)
def test_weather_does_not_gate_reference(monkeypatch, enabled, district, status):
    forecast = AsyncMock(side_effect=TimeoutError)
    monkeypatch.setattr(weather, "forecast", forecast)
    with TestClient(create_app(Settings(weather_enabled=enabled))) as client:
        result = client.post(PATH, json={**BASE, "district_id": district}).json()
    assert forecast.await_count == int(status == "unavailable")
    assert result["weather"]["status"] == status and result["weather_warning_bn"] is None
    assert result["fertilizer"]["reference"]


@pytest.mark.parametrize(
    "change",
    [
        {"crop": "boro"},
        {"mode": "pesticide"},
        {"mode": "ipm"},
        {"growth_stage": "unknown"},
        {"growth_stage": "tuber"},
        {"district_id": "fake"},
        {"issue_id": "spots"},
        {"mode": "ipm", "issue_id": "unknown"},
        {"dose": "1"},
        {"image": "data:"},
    ],
)
def test_closed_guide_before_weather(monkeypatch, change):
    fetch = AsyncMock(side_effect=AssertionError)
    monkeypatch.setattr(weather, "forecast", fetch)
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        assert client.post(PATH, json={**BASE, "district_id": "dhaka", **change}).status_code == 422
    fetch.assert_not_awaited()


def test_guide_shared_admission():
    with TestClient(create_app(Settings())) as client:
        assert client.post(PATH, content=b" " * (BODY_LIMIT + 1)).status_code == 413
        for _ in range(CLIENT_LIMIT - 1):
            assert client.post(PATH, json=BASE).status_code == 200
        assert (
            client.post(
                "/api/v1/crop-health", json={"crop": "aman", "symptoms": ["spots"]}
            ).status_code
            == 429
        )


def test_gallery_sources_and_local_webps():
    root = Path("apps/web")
    folder = root / "src/assets/reference"
    credits = [
        (root / "public/licenses" / name).read_text()
        for name in ("DISEASE-IMAGES.txt", "PHOTOGRAPHY.txt")
    ]
    hashes = set()
    files = set()
    for record in load("disease_library.json"):
        assert record["image"] == record["images"][0]
        assert 1 <= len(record["images"]) <= 3
        for i, photo in enumerate(record["images"]):
            f = folder / photo["file"]
            assert photo["caption_bn"] and photo["alt_bn"] and photo["author"]
            assert photo["page"].startswith("https://commons.wikimedia.org/wiki/File:")
            assert re.fullmatch(
                "https://creativecommons.org/(licenses/by(-sa)?|publicdomain/zero)/[0-9.]+/(us/)?",
                photo["licence_url"],
            )
            assert f.stat().st_size == photo["bytes"] > 0
            assert hashlib.sha256(f.read_bytes()).hexdigest() == photo["sha256"]
            assert re.fullmatch("[0-9a-f]{64}", photo["original_sha256"])
            assert photo["original_sha256"] not in hashes
            hashes.add(photo["original_sha256"])
            files.add(f.name)
            with Image.open(f) as image:
                image.load()
                assert image.format == "WEBP" and image.size == (photo["width"], photo["height"])
                if i:
                    assert max(image.size) <= 960
            if i:
                assert photo["commons_full_resolution_url"].startswith(
                    "https://upload.wikimedia.org/"
                )
                if photo["source_kind"] == "Commons 960px rendition":
                    assert photo["original_url"].startswith("https://thumb.wikimedia.org/")
                    assert "/960px-" in photo["original_url"]
                else:
                    assert photo["original_url"] == photo["commons_full_resolution_url"]
                for notice in credits:
                    for key in (
                        "page",
                        "author",
                        "licence_url",
                        "original_url",
                        "original_sha256",
                        "sha256",
                    ):
                        assert photo[key] in notice
    assert len(hashes) == len(files) >= 18
    assert {f.name for f in folder.glob("*.webp")} == files | {"rice-brown-480.webp"}
