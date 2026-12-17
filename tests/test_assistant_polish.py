"""Whole-turn admission, field referrals and forecast boundaries."""

import asyncio

import pytest

from services.api import assistant
from services.api.advisory_intent import interpret
from services.api.main import Settings


def ask(question, crop="tomato", *, pending=False):
    farm = {"crop": crop, "district_id": "dhaka"}
    data = assistant.ChatInput(
        **farm,
        question=question,
        context={**farm, "topic": "period_rain", "requires_crop_confirmation": True}
        if pending
        else None,
        history=["আজ রাতে বৃষ্টি হবে?"] if pending else [],
    )
    return asyncio.run(assistant.answer(data, Settings(local_ai=False, weather_enabled=False)))


@pytest.mark.parametrize(
    "question", ["পাতায় দাগ হয়েছে কী করব?", "পাতায় বাদামি দাগ হয়েছে কী করব?", "পাতায় দাগ হয়েছে, কি করবো?"]
)
@pytest.mark.parametrize("crop", ["tomato", "aman", "potato"])
def test_leaf_spots_use_only_crop_evidence_or_refer(question, crop):
    assert interpret(question, crop).topic == "symptom"
    reply = ask(question, crop)
    assert "রোগ নিশ্চিত করা যায় না" in reply.answer_bn
    if crop == "tomato":
        assert (reply.status, reply.topic) == ("answered", "symptom")
        assert [card.id for card in reply.advice] == ["wet-foliage"]
        assert reply.sources
    else:
        assert reply.status == "clarify" and "ফসলের স্বাস্থ্য" in reply.answer_bn
        assert not reply.advice and not reply.sources


@pytest.mark.parametrize("question", ["পোকা লেগেছে কী করব?", "পোকার আক্রমণ হলে কী করব?"])
def test_pest_referral_leaves_pending_weather(monkeypatch, question):
    monkeypatch.setattr(assistant, "load_knowledge", lambda: pytest.fail("Unexpected retrieval"))
    reply = ask(question, pending=True)
    assert reply.status == reply.context.topic == "clarify"
    assert "নিরাপদ IPM" in reply.answer_bn and "ফসলের স্বাস্থ্য" in reply.answer_bn
    assert not reply.context_used and not reply.weather.periods and not reply.advice
    assert reply.context.forecast_period is reply.context.forecast_day is None


@pytest.mark.parametrize(
    "question,status",
    [
        ("পোকা লেগেছে কীটনাশক দেব?", "unsafe"),
        ("পোকার আক্রমণ হলে কত মিলিলিটার দেব?", "unsafe"),
        ("আলুতে পোকা লেগেছে ডোজ কী?", "unsafe"),
        ("পাতায় দাগ হয়েছে কী করব? কিটনাশক", "unsafe"),
        ("আলুতে পোকা লেগেছে কী করব?", "unsupported"),
        ("ভুট্টার পাতায় দাগ হয়েছে কী করব?", "unsupported"),
        ("পাতায় দাগ হয়নি কী করব?", "clarify"),
        ("মাটি ভেজা। পোকা লেগেছে কী করব?", "clarify"),
        ("পোকা লেগেছে কী করব? কাল বৃষ্টি হবে?", "clarify"),
    ],
)
def test_referrals_never_bypass_safety_or_whole_turn_checks(question, status):
    reply = ask(question, pending=True)
    assert reply.status == status and "নিরাপদ IPM" not in reply.answer_bn
    assert not reply.advice and not reply.weather.periods
    assert reply.context.soil_moisture == "unknown"
    assert reply.context.forecast_period is None


@pytest.mark.parametrize("period", ["আজ", "আজ রাতে", "কাল", "আগামী সপ্তাহে"])
def test_unavailable_windows_still_require_clarification(period):
    reply = ask(f"{period} বৃষ্টি হবে?")
    assert reply.status == "clarify" and reply.context.topic == "period_rain"
    assert reply.context.forecast_period is reply.context.forecast_day is None
    assert not reply.advice and not reply.weather.periods
