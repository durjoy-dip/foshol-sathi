"""Manual Phase 8.5 regressions: observations, punctuation and crop-safe water care."""

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.api import assistant, local_model
from services.api.advisory import advise
from services.api.assistant import ChatInput, answer
from services.api.main import Settings, create_app
from services.api.schemas import Input, Weather


def ask(question, crop="tomato", context=None, district="dhaka", settings=None):
    return asyncio.run(
        answer(
            ChatInput(question=question, crop=crop, district_id=district, context=context),
            settings or Settings(),
        )
    )


@pytest.mark.parametrize("crop", ["tomato", "aman", "potato"])
@pytest.mark.parametrize(
    "reply,state",
    [
        ("মাটি এখন শুকনো। কী করব?", "dry"),
        ("মাটি এখন শুকনা, কি করবো?", "dry"),
        ("মাটিটা একদম শুষ্ক। কী করব？", "dry"),
        ("মাটি শুকিয়ে গেছে! কি করব?", "dry"),
        ("মাটি এখন শুস্ক; কী করব?", "dry"),
        ("মাটি এখন ভেজা। কী করব?", "wet"),
        ("মাটি এখন ভিজা, কি করবো?", "wet"),
        ("মাটিটা ভিজে আছে! কী করব?", "wet"),
    ],
)
def test_answered_soil_clarification(crop, reply, state):
    initial = ask("সেচ কখন দেব?", crop)
    assert initial.clarification_bn
    result = ask(reply, crop, initial.context)
    assert result.context.soil_moisture == state and result.context_used
    assert result.status == "answered" and result.clarification_bn is None
    assert ("শুকনো বলেছেন" if state == "dry" else "ভেজা বলেছেন") in result.answer_bn
    assert result.answer_bn != initial.answer_bn
    assert result.advice and all(c.crop == crop for c in result.advice)
    assert all(set(c.source_ids) <= {s.id for s in result.sources} for c in result.advice)


@pytest.mark.parametrize("reply,state", [("এখন শুকনা। কী করব?", "dry"), ("ভিজা।", "wet")])
def test_short_reply_only_uses_scoped_irrigation_context(reply, state):
    initial = ask("সেচ কখন দেব?")
    result = ask(reply, context=initial.context)
    assert result.context.soil_moisture == state and result.clarification_bn is None
    other_crop = ask(reply, crop="potato", context=initial.context)
    assert other_crop.context.soil_moisture == "unknown"
    other_district = ask(reply, context=initial.context, district="rajshahi")
    assert other_district.context.soil_moisture == "unknown"


@pytest.mark.parametrize(
    "text",
    [
        "মাটি কি শুকনো?",
        "মাটি ভেজা নাকি শুকনো?",
        "মাটি শুকনো নয়।",
        "মাটি ভেজা না।",
        "মাটি শুকনো থাকলে কী করব?",
        "যদি মাটি ভেজা হয়?",
        "পাতা এখন শুকনো। কী করব?",
        "মাটি ভেজা। মাটি শুকনো।",
        "মাটি শুকনো?",
    ],
)
def test_do_not_invent_soil_observation(text):
    result = ask(text)
    assert result.context.soil_moisture == "unknown"


@pytest.mark.parametrize(
    "crop,first_id",
    [
        ("tomato", "drainage"),
        ("aman", "aman-water"),
        ("potato", "potato-waterlogging"),
    ],
)
@pytest.mark.parametrize(
    "text",
    [
        "জমিতে পানি জমে থাকলে কী করব?",
        "জমিতে পানি আটকে আছে। কী করবো?",
        "জমিতে জল দাঁড়িয়ে আছে!",
        "জলাবদ্ধতা হয়েছে। কী করব？",
    ],
)
def test_standing_water_priority_is_crop_specific(crop, first_id, text):
    result = ask(text, crop)
    assert result.topic == "waterlogging" and result.status == "answered"
    assert result.advice[0].id == first_id and result.clarification_bn is None
    assert all(c.crop == crop for c in result.advice)
    if crop == "aman":
        assert "সব পানি বের" in result.advice[0].text_bn
        assert all(c.id != "drainage" for c in result.advice)
    if crop == "potato":
        assert "নিষ্কাশন" in result.advice[0].text_bn
        assert "soil" not in result.advice[0].id


def test_exact_manual_examples_through_existing_api():
    with TestClient(create_app(Settings())) as client:
        initial = client.post(
            "/api/v1/assistant",
            json={
                "question": "টমেটো গাছে কখন পানি দেব?",
                "crop": "tomato",
                "district_id": "dhaka",
            },
        ).json()
        response = client.post(
            "/api/v1/assistant",
            json={
                "question": "মাটি এখন শুকনো। কী করব?",
                "crop": "tomato",
                "district_id": "dhaka",
                "context": initial["context"],
            },
        )
        assert response.status_code == 200
        b = response.json()
        assert b["context"]["soil_moisture"] == "dry" and b["clarification_bn"] is None
        assert b["advice"][0]["id"] == "soil-watering"
        potato = client.post(
            "/api/v1/assistant",
            json={
                "question": "আলুর জমিতে পানি জমে থাকলে কী করব?",
                "crop": "potato",
                "district_id": "dhaka",
            },
        ).json()
        assert potato["advice"][0]["id"] == "potato-waterlogging"
        assert potato["ai"]["mode"] == "source_lookup"


def test_crop_switch_drops_prior_observation_and_topic():
    prior = ask("মাটি এখন শুকনো। কী করব?")
    for crop in ["aman", "potato"]:
        result = ask("সেচ কখন দেব?", crop, prior.context)
        assert result.context.soil_moisture == "unknown" and result.clarification_bn
        assert not result.context_used and all(c.crop == crop for c in result.advice)


@pytest.mark.parametrize("failure", [False, True])
def test_waterlogging_priority_survives_rerank_and_timeout(monkeypatch, failure):
    monkeypatch.setattr(local_model, "available", lambda: True)

    async def rank(observations, cards, context):
        if failure:
            raise TimeoutError()
        return list(reversed(cards))

    monkeypatch.setattr(assistant, "bounded_rank", rank)
    result = ask("পানি জমে আছে। সেচের আগে কী করব?", "potato", settings=Settings(local_ai=True))
    assert result.advice[0].id == "potato-waterlogging"
    assert result.ai.mode == ("source_lookup" if failure else "ai_selection")


def test_precaution_is_gated_by_observation_not_dry_forecast():
    for symptoms in [[], ["waterlogged"]]:
        _, cards, _, _ = asyncio.run(
            advise(
                Input(crop="potato", district_id="dhaka", symptoms=symptoms),
                Settings(),
                Weather(status="available", precipitation_mm=0),
            )
        )
        ids = [c["id"] for c in cards]
        assert ("potato-waterlogging" in ids) == bool(symptoms)
        if symptoms:
            assert ids[0] == "potato-waterlogging"


def test_api_contract_unchanged():
    assert create_app(Settings()).openapi() == json.loads(Path("docs/openapi.json").read_text())
