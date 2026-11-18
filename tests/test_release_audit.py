"""Regression checks for release blockers using recorded data and isolated I/O."""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from services.api import main, weather
from services.api.main import Settings, create_app

FIXTURE = Path(__file__).parent / "fixtures/dhaka-met-2026-11-17.json"


@pytest.fixture
def replay(monkeypatch, tmp_path):
    cache = json.loads(FIXTURE.read_text())
    recorded = datetime.fromisoformat(cache["retrieved_at"])

    class RecordedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return recorded.astimezone(tz)

    monkeypatch.setattr(weather, "datetime", RecordedClock)
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(weather, "configured", lambda: True)
    (tmp_path / "dhaka.json").write_text(json.dumps(cache))
    return cache


def ask(client, question, **context):
    return client.post(
        "/api/v1/assistant",
        json={
            "district_id": "dhaka",
            "crop": "tomato",
            "question": question,
            **context,
        },
    ).json()


def test_bangla_negation_clears_prior_soil_observation():
    with TestClient(create_app(Settings())) as client:
        previous = ask(client, "মাটি শুকনো। সেচ দেব?")
        assert previous["context"]["soil_moisture"] == "dry"
        for question in [
            "মাটি এখনও শুকিয়ে যায়নি। সেচ দেব?",
            "মাটি শুকনো হবে কি না জানি না। সেচ দেব?",
        ]:
            reply = ask(client, question, context=previous["context"])
            assert reply["context"]["soil_moisture"] == "unknown"
            assert reply["clarification_bn"]
            assert reply["status"] == "clarify" and not reply["advice"]


def test_crop_mismatch_clarifies_and_matching_respects_word_boundaries():
    with TestClient(create_app(Settings())) as client:
        for question in ["ভুট্টার মাটি শুকনো। সেচ দেব?", "ধানের সেচ কীভাবে", "আলুতে সেচ দেব?"]:
            reply = ask(client, question)
            assert reply["status"] == "unsupported"
            assert "আপনি টমেটো বেছে নিয়েছেন" in reply["answer_bn"]
            assert not reply["advice"]
            followup = ask(
                client,
                "তারপর কী করব",
                context=reply["context"],
                history=["টমেটোতে সেচ কখন দেব", question],
            )
            assert followup["status"] == "clarify"
        assert ask(client, "বৃষ্টি হলে কী সাবধানতা নেব?")["status"] == "answered"
        assert ask(client, "টমেটোর সেচ কীভাবে")["status"] == "answered"


@pytest.mark.parametrize(
    "question,crop,matching_crop",
    [
        ("আলুগাছের মাটি শুকনো। সেচ দেব?", "tomato", "potato"),
        ("ধানক্ষেতে পানি জমেছে। কী করব?", "tomato", "aman"),
        ("ধানক্ষেতটিতে পানি জমেছে। কী করব?", "tomato", "aman"),
        ("ধানখেতটার পানি জমে আছে। কী করব?", "potato", "aman"),
        ("আলুগাছগুলোতে সেচ দেব?", "tomato", "potato"),
        ("টমেটোচারাগুলির মাটি শুকনো। সেচ দেব?", "potato", "tomato"),
        ("বোরোধানক্ষেতটিতেও পানি জমেছে। কী করব?", "aman", None),
        ("আমনধানের জমিতে পানি জমেছে। কী করব?", "potato", "aman"),
        ("ভুট্টাখেতে মাটি শুকনো। সেচ দেব?", "tomato", None),
        ("মিষ্টিআলুর মাটি শুকনো। সেচ দেব?", "potato", None),
        ("টমেটোচারার মাটি শুকনো। সেচ দেব?", "potato", "tomato"),
    ],
)
def test_crop_compounds_clarify_mismatches(question, crop, matching_crop):
    with TestClient(create_app(Settings())) as client:
        reply = ask(client, question, crop=crop)
        assert reply["status"] == "unsupported" and "প্রশ্নটি কি এই ফসল নিয়ে?" in reply["answer_bn"]
        assert reply["context"]["soil_moisture"] == "unknown" and not reply["advice"]
        if matching_crop:
            reply = ask(client, question, crop=matching_crop)
            assert reply["status"] == "answered"
            assert reply["advice"] and all(
                card["crop"] == matching_crop for card in reply["advice"]
            )


@pytest.mark.parametrize(
    "question",
    [
        "মাটি শুকনো, নাকি ভেজা বুঝতে পারছি না। সেচ দেব?",
        "মাটি শুকনো। ভেজাও হতে পারে। সেচ দেব?",
        "মাটি ভেজা, কিন্তু শুকনোও লাগছে। সেচ দেব?",
        "মাটি শুকনো। ভেতরে স্যাঁতসেঁতে। সেচ দেব?",
        "মাটি শুকনো। তবে নিশ্চিত নই। সেচ দেব?",
        "মাটি শুকনো, তবে এটা শুধু অনুমান। সেচ দেব?",
        "মাটি শুকনো। এটা আন্দাজমাত্র। সেচ দেব?",
        "ধরুন মাটি শুকনো। সেচ দেব?",
        "মাটি শুকনো, তবে গাছের পাতা দেখে অনুমান করেছি। সেচ দেব?",
        "মাটি ভেজা। এটা অনুমানই। সেচ দেব?",
        "মাটি শুকনো। মনেহয়। সেচ দেব?",
        "মনে হয়, মাটি ভেজা। সেচ দেব?",
        "মাটির ওপর পাতা শুকনো। সেচ দেব?",
        "মাটির অবস্থা বুঝতে পারছি না। সেচ দেব?",
        "ঠিক বলতে পারছি না।",
    ],
)
@pytest.mark.parametrize("prior_soil", ["dry", "wet"])
def test_soil_uncertainty_across_clauses_clears_prior_state(question, prior_soil):
    with TestClient(create_app(Settings())) as client:
        observation = "শুকনো" if prior_soil == "dry" else "ভেজা"
        previous = ask(client, f"মাটি {observation}। সেচ দেব?")
        reply = ask(client, question, context=previous["context"])
        assert reply["context"]["soil_moisture"] == "unknown"
        assert reply["clarification_bn"]
        assert reply["status"] == "clarify" and not reply["advice"]


@pytest.mark.parametrize(
    "question",
    [
        "মাটি শুকনো, নাকি ভেজা বুঝতে পারছি না। সেচ দেব?",
        "মাটি শুকনো, তবে এটা শুধু অনুমান। সেচ দেব?",
        "মনে হয়, মাটি ভেজা। সেচ দেব?",
        "মাটি শুকনো। কিন্তু নিশ্চিত নই।",
    ],
)
def test_soil_conflict_with_no_prior_context(question):
    with TestClient(create_app(Settings())) as client:
        reply = ask(client, question)
        assert reply["context"]["soil_moisture"] == "unknown"
        assert reply["clarification_bn"]
        assert reply["status"] == "clarify" and not reply["advice"]


@pytest.mark.parametrize("prior_soil", [None, "শুকনো"])
@pytest.mark.parametrize(
    "question",
    [
        "মাটি শুকনো কিনা জানি না। সেচ দেব?",
        "মাটি শুকনো, নাকি ভেজা বুঝতে পারছি না। সেচ দেব?",
        "মাটির অবস্থা অজানা। সেচ দেব?",
    ],
)
def test_uncertain_soil_requests_moisture_confirmation_for_known_crop(prior_soil, question):
    with TestClient(create_app(Settings())) as client:
        prior = ask(client, f"মাটি এখন {prior_soil}")["context"] if prior_soil else None
        uncertain = ask(client, question, context=prior)
        followup = ask(client, "সেচ দেব?", context=uncertain["context"])
        for reply in (uncertain, followup):
            assert reply["status"] == "clarify"
            assert reply["context"]["topic"] == "soil_confirmation"
            assert reply["context"]["soil_moisture"] == "unknown"
            assert not reply["context"]["requires_crop_confirmation"]
            assert "ফসল নিশ্চিত" not in reply["answer_bn"]
            assert reply["clarification_bn"] == "মাটি দেখে এখন ভেজা নাকি শুকনো নিশ্চিত করুন।"
            assert not reply["advice"] and not reply["sources"] and not reply["weather"]["periods"]
        resolved = ask(client, "মাটি এখন ভেজা", context=followup["context"])
        assert resolved["context"]["soil_moisture"] == "wet"
        assert resolved["advice"][0]["id"] == "soil-moisture"


def test_uncertain_soil_keeps_an_unresolved_crop_confirmation():
    with TestClient(create_app(Settings())) as client:
        mismatch = ask(client, "কাঁচামরিচের মাটি শুকনো। সেচ দেব?")
        reply = ask(client, "মাটি শুকনো কিনা জানি না। সেচ দেব?", context=mismatch["context"])
        assert reply["context"]["requires_crop_confirmation"]
        assert reply["context"]["soil_moisture"] == "unknown"
        assert not reply["advice"]


@pytest.mark.parametrize(
    "question,state",
    [
        ("মাটি শুকনো, সেচ দেব কি না?", "dry"),
        ("মাটি শুকনো সেচ দেব কি?", "dry"),
        ("মাটিটা এখন ভিজে আছে। সেচ দেব?", "wet"),
    ],
)
def test_soil_statement_survives_separate_action_question(question, state):
    with TestClient(create_app(Settings())) as client:
        reply = ask(client, question)
        assert reply["context"]["soil_moisture"] == state
        assert reply["clarification_bn"] is None


def test_recorded_dhaka_forecast_bangla_periods(replay, monkeypatch):
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: pytest.fail("provider contacted"))
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        for question in ["আগামীকাল বৃষ্টি হবে কি?", "আগামী কাল বৃষ্টি হবে কি?"]:
            reply = ask(client, question)
            assert reply["weather"]["calendar_day"] == "2026-11-19"
            assert reply["weather"]["forecast_start"] == "2026-11-18T18:00:00+00:00"
            assert reply["weather"]["precipitation_mm"] == 46.8
            assert {card["id"] for card in reply["advice"]} == {"drainage", "wet-foliage"}
        followup = ask(client, "তারপর কী করব", context=reply["context"], history=[question])
        assert followup["weather"]["calendar_day"] == "2026-11-19"
        for question in [
            "কাল বৃষ্টি হবে কি?",
            "আগামী সপ্তাহে বৃষ্টি হবে কি?",
            "আজ রাতে বৃষ্টি হবে কি?",
            "আগামীকাল এবং পরশু বৃষ্টি হবে কি?",
        ]:
            reply = ask(client, question)
            assert reply["status"] == "clarify"
            assert not reply["weather"]["periods"] and not reply["advice"]
        reply = ask(client, "বৃষ্টি হলে কী সাবধানতা নেব?")
        assert reply["weather"]["precipitation_mm"] == 0.0
        assert reply["weather"]["calendar_day"] is None


def test_confirmed_forecast_survives_multiple_followups(replay, monkeypatch):
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: pytest.fail("provider contacted"))
    questions = [
        "আগামীকাল বৃষ্টি হবে কি?",
        "তাহলে বৃষ্টি হলে কী করব?",
        "তারপর কী করব?",
        "বৃষ্টির জন্য কী সাবধানতা নেব?",
    ]
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        context = None
        for idx, question in enumerate(questions):
            reply = ask(client, question, context=context, history=questions[:idx])
            context = reply["context"]
            assert context["forecast_day"] == reply["weather"]["calendar_day"] == "2026-11-19"
            assert reply["weather"]["precipitation_mm"] == 46.8
            assert {card["id"] for card in reply["advice"]} == {"drainage", "wet-foliage"}
        # Structured context alone also preserves the day when chat history was trimmed.
        reply = ask(client, "তারপর কী করব?", context=context)
        assert reply["weather"]["precipitation_mm"] == 46.8
        reply = ask(client, questions[2], history=questions[:2])
        assert reply["status"] == "clarify" and not reply["weather"]["periods"]
        reply = ask(client, "তাহলে গরম কেমন হবে?", context=context)
        assert reply["topic"] == "temperature"
        assert reply["weather"]["calendar_day"] == "2026-11-19"
        for question in [
            "আবহাওয়ার সাধারণ পূর্বাভাস দিন।",
            "পরবর্তী সময়ের সাধারণ পূর্বাভাস দিন।",
        ]:
            reply = ask(client, question, context=context)
            assert reply["weather"]["precipitation_mm"] == 0.0
            assert reply["context"]["forecast_day"] is None


@pytest.mark.parametrize(
    "question",
    [
        "দুই ঘণ্টা পর বৃষ্টি হবে কি?",
        "দুঘণ্টার মধ্যে বৃষ্টি হবে কি?",
        "আগামীকাল সকালবেলায় বৃষ্টি হবে?",
        "বৃষ্টি কি এখন থেকে একটু পরে হবে?",
        "তাহলে আধঘণ্টা পরে?",
        "বৃষ্টির পূর্বাভাস আগামীকাল নয়, অন্য দিনেরটা চাই।",
        "আট দিন পর বৃষ্টি হবে কি?",
        "তাহলে ৮ দিন পরে?",
        "বারোদিন পর বৃষ্টি হবে কি?",
    ],
)
def test_unsupported_relative_period_does_not_use_even_confirmed_forecast(
    replay, monkeypatch, question
):
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        confirmed = ask(client, "আগামীকাল বৃষ্টি হবে কি?")
        assert confirmed["context"]["forecast_day"] == "2026-11-19"

        async def unreachable(*args, **kwargs):
            pytest.fail("Ambiguous or unsupported periods must clarify before fetching weather")

        monkeypatch.setattr(weather, "forecast", unreachable)
        reply = ask(client, question, context=confirmed["context"])
        assert reply["status"] == "clarify" and "কোন সময়ের পূর্বাভাস" in reply["answer_bn"]
        assert not reply["weather"]["periods"] and not reply["advice"]
        assert reply["context"]["forecast_day"] is None


@pytest.mark.parametrize(
    "question",
    [
        "দুই ঘণ্টা পর বৃষ্টি হবে কি?",
        "আট দিন পর বৃষ্টি হবে কি?",
        "৮ দিনের মধ্যে বৃষ্টি হবে কি?",
        "একুশ দিন পরে বৃষ্টি হবে কি?",
        "দেড় মাস পর বৃষ্টি হবে কি?",
        "এক বছর পরে বৃষ্টি হবে কি?",
        "বৃহস্পতিবার বৃষ্টি হবে কি?",
    ],
)
def test_unsupported_relative_period_without_context(monkeypatch, question):
    async def unreachable(*args, **kwargs):
        pytest.fail("Relative time request must clarify before fetching weather")

    monkeypatch.setattr(weather, "forecast", unreachable)
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        reply = ask(client, question)
        assert reply["status"] == "clarify" and "কোন সময়ের পূর্বাভাস" in reply["answer_bn"]
        assert not reply["weather"]["periods"] and not reply["advice"]


@pytest.mark.parametrize("context_mode", ["structured", "history_only"])
def test_unsupported_period_stays_unresolved_until_explicit_choice(
    replay, monkeypatch, context_mode
):
    original_forecast = weather.forecast
    forecast = AsyncMock(wraps=original_forecast)
    monkeypatch.setattr(weather, "forecast", forecast)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: pytest.fail("provider contacted"))
    first = "আগামীকাল বৃষ্টি হবে কি?"
    unsupported = "আট দিন পর বৃষ্টি হবে কি?"
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        confirmed = ask(client, first)
        assert confirmed["weather"]["precipitation_mm"] == 46.8
        rejected = ask(client, unsupported, context=confirmed["context"], history=[first])
        assert rejected["status"] == "clarify"
        assert "অন্য নির্দিষ্ট সময়ের পূর্বাভাস এখানে পাওয়া যায় না।" in rejected["answer_bn"]
        history = [first, unsupported]
        context = rejected["context"] if context_mode == "structured" else None
        for question in ("তারপর কী করব?", "বৃষ্টি হবে কি?"):
            unresolved = ask(client, question, context=context, history=history)
            assert unresolved["status"] == "clarify"
            assert not unresolved["advice"] and not unresolved["weather"]["periods"]
            assert unresolved["context"]["forecast_day"] is None
            if context_mode == "structured":
                context = unresolved["context"]
            history.append(question)
        assert forecast.await_count == 1
        question = "টমেটো আগামীকাল?"
        resolved = ask(client, question, context=context, history=history)
        assert resolved["weather"]["calendar_day"] == "2026-11-19"
        assert resolved["weather"]["precipitation_mm"] == 46.8
        assert forecast.await_count == 2
        subsequent = ask(
            client,
            "তারপর কী করব?",
            context=resolved["context"] if context_mode == "structured" else None,
            history=[*history, question],
        )
        if context_mode == "structured":
            assert subsequent["weather"]["precipitation_mm"] == 46.8
        else:
            assert subsequent["status"] == "clarify" and not subsequent["weather"]["periods"]


@pytest.mark.parametrize("backoff", [{"blocked": True}, {"until": 1794953039.882576}])
def test_weather_uses_recorded_cache_during_provider_backoff(replay, monkeypatch, backoff):
    (weather.CACHE_DIR / "provider-backoff.json").write_text(json.dumps(backoff))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: pytest.fail("provider contacted"))
    w = asyncio.run(weather.forecast("dhaka", calendar_day="tomorrow"))
    assert w.status == "available" and w.precipitation_mm == 46.8
    assert asyncio.run(weather.forecast("feni")).status == "unavailable"


def test_dated_weather_followup_across_midnight_requires_confirmation(replay, monkeypatch):
    question = "আগামী কাল বৃষ্টি হবে কি?"
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        first = ask(client, question)
        assert first["context"]["forecast_day"] == "2026-11-19"
        original = weather.tomorrow_date
        monkeypatch.setattr(weather, "tomorrow_date", lambda: original() + timedelta(days=1))

        async def unreachable(*args, **kwargs):
            pytest.fail("A follow-up must confirm the new date before fetching weather")

        monkeypatch.setattr(weather, "forecast", unreachable)
        reply = ask(client, "তারপর কী করব", context=first["context"], history=[question])
        assert reply["status"] == "clarify"
        assert not reply["advice"] and not reply["weather"]["periods"]


@pytest.mark.parametrize(
    "failure",
    ["mkdir", "read", "prewrite", "provider_backoff_write", "response_write", "error_write"],
)
def test_cache_storage_failure_keeps_advice(monkeypatch, tmp_path, failure):
    monkeypatch.setattr(weather, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(weather, "_pending_writes", {})
    monkeypatch.setattr(weather, "configured", lambda: True)
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    original_write = weather.write_cache
    original_client = httpx.AsyncClient
    case_cache = tmp_path / "dhaka.json"
    if failure == "mkdir":
        case_cache.touch()
        monkeypatch.setattr(weather, "CACHE_DIR", case_cache)
    elif failure == "read":
        case_cache.mkdir()

    attempts = 0
    calls = 0

    def write(path, record):
        nonlocal attempts
        attempts += 1
        if failure == "prewrite" or attempts > 1:
            raise OSError("isolated cache write failure")
        original_write(path, record)

    def provider(request):
        nonlocal calls
        calls += 1
        if failure == "provider_backoff_write":
            return httpx.Response(429)
        if failure == "response_write":
            from datetime import UTC

            from test_weather import payload

            return httpx.Response(200, json=payload(datetime.now(UTC)))
        return httpx.Response(500)

    monkeypatch.setattr(weather, "write_cache", write)
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: original_client(transport=httpx.MockTransport(provider), **kw),
    )
    with TestClient(create_app(Settings(weather_enabled=True))) as client:
        r = client.post("/api/v1/analyze", data={"crop": "tomato", "district_id": "dhaka"})
        assert r.status_code == 200
        assert r.json()["weather"]["status"] == "unavailable"
        assert r.json()["ai"]["mode"] == "source_lookup" and r.json()["advice"]
        b = ask(client, "আগামীকাল বৃষ্টি হবে কি?")
        assert b["weather"]["status"] == "unavailable" and b["advice"]
    assert calls == int(failure in {"provider_backoff_write", "response_write", "error_write"})


@pytest.mark.parametrize(
    "missing",
    [
        None,
        "index.html",
        ".vite/manifest.json",
        "assets/main.js",
        "assets/main.css",
        "assets/leaf.webp",
        "licenses/PHOTOGRAPHY.txt",
    ],
)
def test_readiness_checks_assembled_frontend(monkeypatch, tmp_path, missing):
    monkeypatch.setattr(main, "ROOT", tmp_path)
    dist = tmp_path / "apps/web/dist"
    files = {
        "index.html": '<html lang="bn"><script src="/assets/main.js"></script>'
        '<link rel="stylesheet" href="/assets/main.css"></html>',
        ".vite/manifest.json": json.dumps(
            {
                "index.html": {"file": "assets/main.js", "css": ["assets/main.css"]},
                "leaf.webp": {"file": "assets/leaf.webp"},
            }
        ),
        "assets/main.js": "console.log('fixture')",
        "assets/main.css": "body {}",
        "assets/leaf.webp": "image fixture",
        "licenses/PHOTOGRAPHY.txt": "attribution fixture",
    }
    for name, content in files.items():
        if name != missing:
            path = dist / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    with TestClient(create_app(Settings())) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == (503 if missing else 200)
        if not missing:
            assert client.get("/").headers["content-type"].startswith("text/html")
            for asset in (
                "assets/main.js",
                "assets/main.css",
                "assets/leaf.webp",
                "licenses/PHOTOGRAPHY.txt",
            ):
                assert client.get("/" + asset).text == files[asset]
        elif missing == "index.html":
            assert client.get("/").status_code == 503


def test_provider_cooldown_survives_transient_atomic_write_failure(replay, monkeypatch):
    monkeypatch.setattr(weather, "_pending_writes", {})
    monkeypatch.setenv("MET_CONTACT", "fixture@test.invalid")
    original_replace = Path.replace
    original_client = httpx.AsyncClient
    now = datetime.fromisoformat(replay["retrieved_at"])
    replay["next_request"] = now.timestamp()
    (weather.CACHE_DIR / "dhaka.json").write_text(json.dumps(replay))
    requests = []
    write_failure = True

    def replace(self, target):
        if write_failure and target.name == "provider-backoff.json":
            raise PermissionError("isolated failure writing provider backoff")
        return original_replace(self, target)

    def provider(request):
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After": "20000"})

    monkeypatch.setattr(Path, "replace", replace)
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: original_client(transport=httpx.MockTransport(provider), **kw),
    )
    cached = asyncio.run(weather.forecast("dhaka", calendar_day="tomorrow"))
    assert cached.status == "available" and cached.precipitation_mm == 46.8
    assert not (weather.CACHE_DIR / "provider-backoff.json").exists()
    write_failure = False
    assert asyncio.run(weather.forecast("feni")).status == "unavailable"
    assert len(requests) == 1
    backoff = json.loads((weather.CACHE_DIR / "provider-backoff.json").read_text())
    assert backoff["until"] == now.timestamp() + 20000


@pytest.mark.parametrize(
    "question",
    [
        "কাঁচামরিচের মাটি শুকনো। সেচ দেব?",
        "ফুলকপির জমিতে পানি জমেছে। কী করব?",
        "কুমড়ালতার মাটি ভেজা। সেচ দেব?",
        "সেচ দেব? অচেনাফসলের জন্য।",
        "আলুর আর টমেটোর জমিতে সেচ দেব?",
    ],
)
def test_unresolved_crop_blocks_all_retrieval_and_needs_confirmation(monkeypatch, question):
    from services.api import assistant

    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        first = ask(c, "মাটি শুকনো। সেচ দেব?")
        with monkeypatch.context() as blocked:

            def unreachable(*args, **kwargs):
                pytest.fail("Unresolved turn reached retrieval or weather")

            blocked.setattr(assistant, "load_knowledge", unreachable)
            blocked.setattr(weather, "forecast", unreachable)
            for prior in [None, first["context"]]:
                r = ask(c, question, context=prior)
                assert r["status"] in {"clarify", "unsupported"}
                assert not r["advice"] and not r["sources"]
                assert r["context"]["soil_moisture"] == "unknown"
                r = ask(c, "সেচ দেব?", context=r["context"])
                assert r["status"] == "clarify" and not r["advice"]
        confirmed = ask(c, "নির্বাচিত ফসল টমেটো", context=r["context"])
        assert not confirmed["advice"]
        resolved = ask(c, "মাটি এখন ভেজা", context=confirmed["context"])
        assert resolved["context"]["soil_moisture"] == "wet"


@pytest.mark.parametrize("form", ["টম্যাটোর", "টমেটোগাছপালায়", "টমাটো-চারাগুলিতে", "tomato"])
def test_crop_forms_require_matching_selection(form):
    with TestClient(create_app(Settings())) as c:
        question = form + " জমিতে পানি জমেছে। কী করব?"
        assert not ask(c, question, crop="potato")["advice"]
        assert ask(c, question)["advice"][0]["id"] == "drainage"


@pytest.mark.parametrize("prior", ["শুকনো", "ভেজা"])
@pytest.mark.parametrize(
    "question",
    [
        "মাটির অবস্থা অজানা। সেচ দেব?",
        "মাটি শুকনো। ভুলও হতে পারে। সেচ দেব?",
        "ভেতরে ভেজা কিন্তু ওপরে শুকনো।",
        "মাটি শুকনো? সেচ দেব?",
        "টমেটোপাতা শুকনো",
        "মাটি ভেজা। পরে দেখে জানাব।",
    ],
)
def test_uncertain_turn_cannot_reuse_or_create_moisture(prior, question):
    with TestClient(create_app(Settings())) as c:
        observed = ask(c, "মাটি " + prior)
        for context in (None, observed["context"]):
            rejected = ask(c, question, context=context)
            assert rejected["status"] == "clarify" and not rejected["advice"]
            assert rejected["context"]["soil_moisture"] == "unknown"
            follow = ask(c, "তারপর কী করব?", context=rejected["context"])
            assert not follow["advice"]
        repaired = ask(c, "টমেটোর মাটি এখন শুকনো", context=rejected["context"])
        assert repaired["advice"][0]["id"] == "soil-watering"


@pytest.mark.parametrize(
    "question",
    [
        "নভেম্বরের বিশ তারিখে বৃষ্টি হবে?",
        "বিশ তারিখে বৃষ্টি হবে?",
        "নভেম্বরে বৃষ্টি হবে?",
        "আগামীকাল বিকালে বৃষ্টি হবে?",
        "বিকালে বৃষ্টি হবে?",
        "আগামীকাল ছাড়া আর কবে বৃষ্টি হবে?",
        "আগামীকাল বৃষ্টি হবে? শুধু প্রথম প্রহরে।",
        "৩১/১১/২০২৬ বৃষ্টি হবে?",
        "2026-11-20 বৃষ্টি হবে?",
    ],
)
def test_unsupported_period_requires_explicit_recovery(replay, monkeypatch, question):
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        prior = ask(c, "আগামীকাল বৃষ্টি হবে?")
        with monkeypatch.context() as blocked:
            blocked.setattr(
                weather, "forecast", AsyncMock(side_effect=AssertionError("wrong window"))
            )
            for state in (None, prior["context"]):
                rejected = ask(c, question, context=state)
                assert rejected["status"] == "clarify" and not rejected["weather"]["periods"]
                assert not rejected["advice"] and rejected["context"]["forecast_day"] is None
                again = ask(c, "বৃষ্টি হবে?", context=rejected["context"])
                assert again["status"] == "clarify" and not again["weather"]["periods"]
        corrected = ask(c, "টমেটো সাধারণ পূর্বাভাস দিন", context=rejected["context"])
        assert corrected["weather"]["precipitation_mm"] == 0.0


@pytest.mark.parametrize(
    "date_text",
    [
        "আগামীকাল",
        "আগামী কাল",
        "আগামিকাল",
        "2026-11-19",
        "১৯/১১/২০২৬",
        "১৯ নভেম্বর ২০২৬",
    ],
)
def test_supported_dates_resolve_to_same_dhaka_window(replay, date_text):
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        r = ask(c, date_text + " বৃষ্টি হবে?")
        assert r["context"]["forecast_period"] == "tomorrow"
        assert r["weather"]["calendar_day"] == "2026-11-19"
        assert r["weather"]["precipitation_mm"] == 46.8


def test_unconsumed_text_anywhere_invalidates_every_actionable_template():
    from services.api.advisory_intent import interpret

    for prompt in [
        "টমেটোর পাতা হলুদ হচ্ছে কেন?",
        "মাটি শুকনো। সেচ দেব?",
        "শীতকালে টমেটোর যত্ন কীভাবে নেব?",
        "আগামীকাল বৃষ্টি হবে?",
        "তাহলে কী করব?",
        "মাটি প্রস্তুত করব কীভাবে",
        "টমেটো কখন তুলব",
        "সেচ দেব?",
        "জমিতে পানি জমেছে। কী করব?",
        "গরম কেমন হবে?",
    ]:
        tokens = prompt.split()
        assert interpret(prompt, "tomato").topic != "unparsed"
        for extra in ["অপরিচিতফসল", "বাদে", "সম্ভবত", "বিকালে", "perhaps"]:
            for index in range(len(tokens) + 1):
                changed = " ".join(tokens[:index] + [extra] + tokens[index:])
                assert interpret(changed, "tomato").topic == "unparsed", changed


def test_stale_or_unbound_context_cannot_drive_a_followup(replay):
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        prior = ask(c, "আগামীকাল বৃষ্টি হবে?")
        for changes in [
            {"growth_stage": "harvest"},
            {"district_id": "rajshahi"},
            {"crop": "potato"},
        ]:
            r = ask(c, "তারপর কী করব?", context=prior["context"], **changes)
            assert r["status"] == "clarify" and not r["advice"]
        legacy = ask(c, "তারপর কী করব?", history=["আগামীকাল বৃষ্টি হবে?"])
        assert not legacy["advice"] and not legacy["weather"]["periods"]
        unselected = c.post(
            "/api/v1/assistant", json={"question": "সেচ দেব?", "district_id": "dhaka"}
        )
        assert not unselected.json()["advice"]


@pytest.mark.parametrize(
    "last",
    [
        "আগামীকাল বিকালে বৃষ্টি হবে?",
        "নভেম্বরের বিশ তারিখে বৃষ্টি হবে?",
        "সাধারণ পূর্বাভাস দিন",
        "2026-11-20 বৃষ্টি হবে?",
    ],
)
def test_disagreeing_context_and_transcript_cannot_resume_a_forecast(replay, monkeypatch, last):
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        confirmed = ask(c, "আগামীকাল বৃষ্টি হবে?")
        monkeypatch.setattr(
            weather, "forecast", AsyncMock(side_effect=AssertionError("stale context"))
        )
        follow = ask(c, "তারপর কী করব?", context=confirmed["context"], history=[last])
        assert follow["status"] == "clarify" and not follow["advice"]
        assert not follow["weather"]["periods"] and follow["context"]["forecast_day"] is None


def test_ambiguous_numeric_date_cannot_select_either_calendar_interpretation(monkeypatch):
    from datetime import date

    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        monkeypatch.setattr(
            weather, "forecast", AsyncMock(side_effect=AssertionError("ambiguous date"))
        )
        for tomorrow in [date(2027, 3, 4), date(2027, 4, 3)]:
            monkeypatch.setattr(weather, "tomorrow_date", lambda day=tomorrow: day)
            r = ask(c, "০৩/০৪/২০২৭ বৃষ্টি হবে?")
            assert r["status"] == "clarify" and not r["weather"]["periods"]


def test_period_validation_and_safe_location_qualified_question(replay, monkeypatch):
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        r = ask(c, "টমেটো গাছে বৃষ্টি হলে কী সাবধানতা নেব?")
        assert r["status"] == "answered" and r["context"]["forecast_period"] == "rolling"
        r = ask(c, "আগামীকাল বৃষ্টি হবে?")
        context = r["context"]
        context.pop("forecast_period")
        monkeypatch.setattr(
            weather, "forecast", AsyncMock(side_effect=AssertionError("unbound period"))
        )
        r = ask(c, "তারপর কী করব?", context=context)
        assert r["status"] == "clarify" and not r["advice"]
