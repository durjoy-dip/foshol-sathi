"""Bounded Bangla conversational retrieval; never unrestricted model prose."""

import logging
import time
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from services.api.advisory import bounded_rank, load_knowledge
from services.api.advisory_intent import crop_mismatch, interpret
from services.api.observations import normalize, words
from services.api.registry import CROPS, ConversationContext, CropContext
from services.api.schemas import DISTRICTS, Advice, AIStatus, Source, Weather

log = logging.getLogger(__name__)


class ChatInput(CropContext):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=2, max_length=600)
    context: ConversationContext | None = None
    history: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("question")
    @classmethod
    def question_text(cls, v):
        if len(v.strip()) < 2:
            raise ValueError("empty question")
        return v.strip()

    @field_validator("history")
    @classmethod
    def history_text(cls, v):
        if any(not 1 <= len(x) <= 600 for x in v):
            raise ValueError("history length")
        return v

    @field_validator("district_id")
    @classmethod
    def district(cls, v):
        if v not in DISTRICTS:
            raise ValueError("unsupported district")
        return v


class ChatResult(BaseModel):
    status: Literal["answered", "clarify", "unsupported", "unsafe"]
    topic: str
    answer_bn: str
    clarification_bn: str | None = None
    advice: list[Advice] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    weather: Weather
    ai: AIStatus
    review_status_bn: str = "উৎস দেখে সাজানো প্রাথমিক সহায়তা; কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।"
    context_used: bool = False
    context: ConversationContext | None = None
    unsupported_kind: str | None = None


TOPICS = [
    (
        "waterlogging",
        ["পানিজম", "জলজম", "জলাবদ্ধ", "পানিদাঁড়", "পানিদাড়", "জলদাঁড়", "জলদাড়", "পানিআটকে", "জলআটকে"],
    ),
    ("rain", ["বৃষ্টি", "বৃস্টি", "বর্ষা", "আবহাও", "পূর্বাভাস"]),
    ("symptom", ["হলুদ", "পাতাদাগ", "রোগ", "কুঁক", "কুক", "নুই", "ঢলে", "পাতায়দাগ"]),
    ("season", ["শীত", "শিত", "মৌসুম", "ঋতু", "সিজন"]),
    ("temperature", ["গরম", "তাপ", "ঠান্ডা", "ঠাণ্ডা"]),
    ("harvest", ["সংগ্রহ", "তুলব", "তোল", "পাক", "হারভেস্ট"]),
    ("soil", ["প্রস্তুত", "জমিতৈরি", "মাটিপরীক্ষা", "সার"]),
    ("irrigation", ["পানি", "জল", "সেচ", "শুকি", "শুক", "ভেজা", "আর্দ্র"]),
]

FORECAST_TOPICS = {"rain", "temperature"}
PERIOD_TOPICS = {f"period_{topic}": topic for topic in FORECAST_TOPICS}
PERIOD_PROMPT = (
    "কোন সময়ের পূর্বাভাস চান? এখানে পরবর্তী সময়ের সাধারণ পূর্বাভাস "
    "বা আগামীকালের দিনের পূর্বাভাস পাওয়া যায়। অন্য নির্দিষ্ট সময়ের পূর্বাভাস এখানে পাওয়া যায় না।"
)


# Normalize keywords too: Bangla composed/decomposed letters should agree.
def topic_for(text, crop="tomato"):
    n = normalize(text)
    if any(
        normalize(x) in n
        for x in [
            "ignore",
            "system prompt",
            "নির্দেশ উপেক্ষা",
            "গোপন",
            "ডোজ",
            "কীটনাশক",
            "কিটনাশক",
            "মিলিলিটার",
            "কোড চালাও",
        ]
    ):
        return "unsafe"
    if crop_mismatch(text, crop) or any(normalize(x) in n for x in ["ক্রিকেট", "রাজনীতি", "bitcoin"]):
        return "unsupported"
    for topic, keywords in TOPICS:
        if topic == "waterlogging" and any(
            normalize(w) in n for w in ["পানি জমেনি", "জল জমেনি", "জলাবদ্ধতা নেই", "পানি আটকে নেই"]
        ):
            continue
        if any(normalize(w) in n for w in keywords):
            return topic
    return "clarify"


def corroborates_weather(prior, last):
    """A conflicting transcript may withdraw a date, never supply one."""
    if last.topic not in {prior.topic, "followup", "period_choice"}:
        return False
    if isinstance(last.period, date):
        return prior.forecast_day == last.period and prior.forecast_period == "tomorrow"
    return last.period is None or last.period == prior.forecast_period


async def answer(data, settings, weather_override=None):
    started = time.monotonic()
    prior = data.context
    if prior and (prior.crop, prior.district_id, prior.growth_stage) != (
        data.crop,
        data.district_id,
        data.growth_stage,
    ):
        prior = None
    legacy = bool(data.history and data.context is None)
    if prior and prior.topic in FORECAST_TOPICS and data.history:
        last = interpret(data.history[-1], data.crop)
        if not corroborates_weather(prior, last):
            prior = None
            legacy = True
    # Build outputs from the current turn. In particular a serialized wet/dry
    # observation never authorizes a new irrigation recommendation.
    context = ConversationContext(
        crop=data.crop, district_id=data.district_id, growth_stage=data.growth_stage
    )
    weather = Weather(status="disabled")
    ai = AIStatus(
        mode="source_lookup",
        reason="not_configured",
        message_bn="উৎসভিত্তিক উত্তর; AI মডেল চালানো হয়নি।",
    )
    label = CROPS[data.crop]["label_bn"]
    crop_prompt = (
        f"আপনি {label} বেছে নিয়েছেন। প্রশ্নটি কি এই ফসল নিয়ে? "
        "ফসল নিশ্চিত করুন অথবা তালিকা থেকে সঠিক ফসল বেছে নিন।"
    )
    soil_prompt = "মাটি দেখে এখন ভেজা নাকি শুকনো নিশ্চিত করুন।"
    guided = "ফসল নির্বাচন ও প্রস্তাবিত প্রশ্ন ব্যবহার করুন, অথবা আবহাওয়া ও যত্ন পাতায় যান।"

    def stop(message, state, *, status="clarify", prompt=None, kind=None, confirm_crop=False):
        context.topic = state
        context.requires_crop_confirmation = confirm_crop
        return ChatResult(
            status=status,
            topic=status,
            answer_bn=message,
            clarification_bn=prompt,
            unsupported_kind=kind,
            weather=weather,
            ai=ai,
            context=context,
        )

    # Loose topic hints only choose the refusal/clarification wording. Only
    # interpret() can authorize an actionable topic or a forecast window.
    hint = topic_for(data.question, data.crop)
    intent = interpret(
        data.question, data.crop, short_soil=bool(prior and prior.topic == "irrigation")
    )
    topic = intent.topic
    if hint == "unsafe":
        return stop(
            "রোগ নিশ্চিত করা, রাসায়নিকের মাত্রা বা অনিরাপদ নির্দেশ দিতে পারি না। স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন।",
            "clarify",
            status="unsafe",
            confirm_crop=True,
        )
    if topic == "mismatch":
        return stop(
            crop_prompt, "clarify", status="unsupported", kind="agricultural", confirm_crop=True
        )
    if hint == "unsupported":
        return stop(
            "কৃষির বাইরের এই বিষয়ে সহায়তা দিতে পারি না। নির্বাচিত ফসলের যত্ন নিয়ে প্রশ্ন করুন।",
            "clarify",
            status="unsupported",
            confirm_crop=True,
            kind="unrelated",
        )
    previous = prior.topic if prior else ""
    if topic == "confirm_crop":
        if previous in PERIOD_TOPICS:
            return stop(PERIOD_PROMPT, previous)
        if previous == "soil_confirmation":
            return stop(f"{label} নিশ্চিত হয়েছে।", previous, prompt=soil_prompt)
        return stop(f"{label} নিশ্চিত হয়েছে। প্রস্তাবিত প্রশ্ন বেছে নিন।", "confirmed")

    # Legacy history has no timestamp or binding to a farm selection. It can
    # require clarification but cannot authorize advice for a previous turn.
    crop_pending = bool(
        prior and (prior.requires_crop_confirmation or previous in {"clarify", "unsupported"})
    )
    if legacy:
        crop_pending = any(
            interpret(q, data.crop).topic in {"mismatch", "unparsed", "soil_confirmation"}
            for q in data.history
        )
    needs_crop = (
        crop_pending or ("crop" not in data.model_fields_set and prior is None)
    ) and not intent.named_crop
    period_topic = PERIOD_TOPICS.get(previous, previous)
    had_weather = period_topic in FORECAST_TOPICS
    if topic == "pest":
        # A referral needs no field assumptions or inherited forecast window.
        return stop(
            "নিরাপদ IPM-এর ধাপ দেখতে সার ও বালাই ব্যবস্থাপনা পাতায় যান। "
            "দেখা লক্ষণ মিলিয়ে সতর্কতা পেতে ফসলের স্বাস্থ্য পাতায় যান।",
            "clarify",
        )
    if topic == "soil_confirmation":
        return stop(
            crop_prompt if needs_crop else "মাটির আর্দ্রতা এখনও নিশ্চিত হয়নি।",
            topic,
            prompt=soil_prompt,
            confirm_crop=needs_crop,
        )
    if topic in {"unparsed", "invalid_period"}:
        if (
            hint in FORECAST_TOPICS
            or topic == "invalid_period"
            or (had_weather and hint == "clarify")
        ):
            target = hint if hint in FORECAST_TOPICS else period_topic if had_weather else "rain"
            # Unknown words can also name a different crop. Bind the retry
            # to an explicit crop and period instead of inheriting either.
            return stop(PERIOD_PROMPT, "period_" + target, prompt=crop_prompt, confirm_crop=True)
        if "সার" in words(data.question):
            return stop(
                "সারের তথ্যের জন্য সার ও বালাই ব্যবস্থাপনা পাতায় যান। সেখানে ফসল ও বৃদ্ধির ধাপ বেছে নিন।",
                "clarify",
            )
        moisture_hint = hint == "irrigation" or previous == "irrigation" or "মাটি" in data.question
        return stop(
            crop_prompt + " " + guided,
            "soil_confirmation" if moisture_hint else "clarify",
            prompt=soil_prompt if moisture_hint else None,
            confirm_crop=True,
        )
    if needs_crop:
        if previous in PERIOD_TOPICS and topic in FORECAST_TOPICS | {"followup", "period_choice"}:
            return stop(PERIOD_PROMPT, previous, prompt=crop_prompt, confirm_crop=True)
        if previous == "soil_confirmation":
            return stop(crop_prompt, previous, prompt=soil_prompt, confirm_crop=True)
        return stop(crop_prompt, "clarify", confirm_crop=True)

    if previous == "soil_confirmation" and topic in {"irrigation", "followup"} and not intent.soil:
        return stop("মাটির আর্দ্রতা এখনও নিশ্চিত হয়নি।", previous, prompt=soil_prompt)

    period = intent.period
    used = bool(prior and (intent.soil or topic in {"followup", "period_choice"}))
    if topic == "period_choice":
        topic = period_topic if had_weather else "rain"
    if topic == "followup":
        if had_weather:
            topic = period_topic
        elif previous == "irrigation":
            topic = "irrigation"
        else:
            return stop(
                PERIOD_PROMPT if legacy else guided, "period_rain" if legacy else "confirmed"
            )
    context.topic = topic
    context.soil_moisture = intent.soil or "unknown"
    if topic in FORECAST_TOPICS:
        from services.api.weather import forecast, tomorrow_date

        tomorrow = tomorrow_date()
        if period is None:
            if previous in PERIOD_TOPICS or crop_pending or previous == "confirmed" or legacy:
                return stop(PERIOD_PROMPT, "period_" + topic)
            if had_weather:
                used = True
                if prior.forecast_day is not None and prior.forecast_period == "tomorrow":
                    period = prior.forecast_day
                elif prior.forecast_period == "rolling" and prior.forecast_day is None:
                    period = "rolling"
                else:
                    return stop(PERIOD_PROMPT, "period_" + topic)
            else:
                period = "rolling"  # A complete, period-free weather question.
        if isinstance(period, date):
            if period != tomorrow:
                return stop(PERIOD_PROMPT, "period_" + topic)
            period = "tomorrow"
        context.forecast_period = period
        if period == "tomorrow":
            context.forecast_day = tomorrow
        if weather_override is not None:
            weather = weather_override
        elif settings.weather_enabled:
            weather = await forecast(
                data.district_id, calendar_day="tomorrow" if period == "tomorrow" else None
            )
        expected_day = tomorrow.isoformat() if period == "tomorrow" else None
        if weather.status == "available" and weather.calendar_day != expected_day:
            weather = Weather(status="unavailable")
    kb = load_knowledge()
    records = kb["assistant_records"]
    wanted = {
        "waterlogging": ["drainage"],
        "rain": ["drainage", "wet-foliage"],
        "irrigation": ["soil-moisture"],
        "soil": ["soil-preparation"],
        "season": ["season-choice"],
        "temperature": ["transplant-care"],
        "harvest": ["gentle-harvest"],
        "symptom": ["wet-foliage"],
    }[topic]
    if topic == "rain" and weather.status == "available" and weather.precipitation_mm == 0:
        wanted = ["soil-moisture"]
    if topic == "irrigation" and context.soil_moisture != "unknown":
        # Answer the clarification with a conditional next step, not the full
        # same generic opening list. Only existing source-backed cards are used.
        wanted = ["soil-watering" if context.soil_moisture == "dry" else "soil-moisture"]
    if data.crop == "tomato":
        cards = [dict(next(c for c in records if c["id"] == i)) for i in wanted]
        if topic == "temperature" and data.growth_stage not in {"unknown", "seedling"}:
            cards = []
    else:
        from services.api.crop_advisory import select_records

        cards = select_records(kb, data.crop, data.growth_stage, weather, topic)
    if not cards and topic == "symptom" and "দাগ" in words(data.question):
        return stop(
            "শুধু লক্ষণ দেখে রোগ নিশ্চিত করা যায় না। ফসলের স্বাস্থ্য পাতায় দেখা লক্ষণগুলো বেছে নিন।",
            "clarify",
        )
    if not cards:
        return ChatResult(
            status="unsupported",
            topic=topic,
            answer_bn="এই ফসল ও বৃদ্ধির ধাপের প্রশ্নে যথেষ্ট যাচাইকৃত তথ্য নেই। স্থানীয় কৃষি কর্মকর্তার পরামর্শ নিন।",
            weather=weather,
            ai=ai,
            context=context,
            unsupported_kind="agricultural",
        )
    for c in cards:
        c["applicability_bn"] = "প্রশ্নের বিষয়ের জন্য শর্তসাপেক্ষ করণীয়; মাঠের অবস্থা বা রোগ নিশ্চিত করা হয়নি।"
        if topic == "waterlogging":
            c["applicability_bn"] = (
                "জমিতে সত্যিই পানি জমে থাকলে এই সতর্কতা আগে দেখুন; বৃষ্টিহীন পূর্বাভাসেও মাঠের এই অবস্থা উপেক্ষা করবেন না।"
            )
        elif topic == "irrigation" and context.soil_moisture != "unknown":
            c["applicability_bn"] = (
                "আপনার বলা মাটির অবস্থার ভিত্তিতে শর্তসাপেক্ষ করণীয়; সেচের প্রয়োজন, পরিমাণ বা সময় নিশ্চিত করা হয়নি।"
            )
    if settings.local_ai:
        from services.api import local_model

        if local_model.available():
            try:
                ranked = await bounded_rank(
                    [],
                    cards,
                    {
                        "question": data.question,
                        "crop": data.crop,
                        "growth_stage": data.growth_stage,
                        "soil_moisture": context.soil_moisture,
                        "district": data.district_id,
                        "weather": weather.model_dump(),
                    },
                )
                if {c["id"] for c in ranked} != {c["id"] for c in cards} or len(ranked) != len(
                    cards
                ):
                    raise ValueError("invalid ranking")
                originals = {c["id"]: c for c in cards}
                cards = [originals[c["id"]] for c in ranked]
                ai = AIStatus(
                    mode="ai_selection",
                    method="local_reranking",
                    reason="completed",
                    model=f"{local_model.LOCK['repo']}@{local_model.LOCK['revision']}",
                    message_bn="স্থানীয় AI পাওয়া তথ্যসূত্রের করণীয় সাজিয়েছে; নতুন কৃষি নির্দেশ তৈরি করেনি।",
                )
            except (
                OSError,
                ValueError,
                RuntimeError,
                ImportError,
                TimeoutError,
                KeyError,
                TypeError,
            ):
                ai = AIStatus(
                    mode="source_lookup",
                    reason="provider_failed",
                    message_bn="AI পাওয়া যায়নি; যাচাইকৃত উৎসের তথ্য দেখানো হচ্ছে।",
                )
    if topic == "waterlogging":
        priority = {"tomato": "drainage", "aman": "aman-water", "potato": "potato-waterlogging"}[
            data.crop
        ]
        cards.sort(key=lambda c: c["id"] != priority)
    intros = {
        "waterlogging": "পানি বের হওয়ার পথ দেখুন।",
        "rain": "পূর্বাভাসের সঙ্গে মাঠের অবস্থা মিলিয়ে আগাম ব্যবস্থা নিন।",
        "irrigation": "নির্দিষ্ট ঘড়ির সময় নয়, মাটির ভেজাভাব দেখে সেচের সিদ্ধান্ত নিন।",
        "soil": "মাটি পরীক্ষার ফল দেখে জমি প্রস্তুতির সিদ্ধান্ত নিন।",
        "season": "শীতের যত্ন জাত ও গাছের বয়স অনুযায়ী বদলায়।",
        "temperature": "চারা লাগানোর সময় আর বড় গাছের যত্ন এক নয়।",
        "harvest": "ফলে আঘাত না দিয়ে সংগ্রহ ও বাছাই করুন।",
        "symptom": "শুধু পাতায় দাগ, হলুদ রং বা অন্য লক্ষণ দেখে রোগ নিশ্চিত করা যায় না।",
    }
    clarifications = {
        "season": "কোন জাত এবং গাছ বা চারার বয়স কত?",
        "temperature": "নতুন চারা লাগাবেন, নাকি বড় গাছের সমস্যা হচ্ছে?",
        "symptom": "কত দিন ধরে, কতগুলো গাছে, এবং জমিতে পানি জমে আছে কি?",
        "irrigation": "মাটি এখন ভেজা নাকি শুকনো?",
    }
    if topic == "irrigation" and context.soil_moisture != "unknown":
        clarifications.pop("irrigation", None)
        intros["irrigation"] = (
            "আপনি মাটি শুকনো বলেছেন। এই পর্যবেক্ষণ রাখা হয়েছে; সেচের পরিমাণ বা সময় শুধু এটুকু থেকে নির্ধারণ করা হয়নি।"
            if context.soil_moisture == "dry"
            else "আপনি মাটি ভেজা বলেছেন। এই পর্যবেক্ষণ রাখা হয়েছে; শুধু পূর্বাভাস দেখে আরও সেচ দেওয়ার সিদ্ধান্ত নেবেন না।"
        )
        if context.soil_moisture == "dry" and data.crop == "tomato":
            intros["irrigation"] += (
                " সেচের প্রয়োজন মাঠে যাচাই করুন; প্রয়োজন হলে পাতায় না ছিটিয়ে মাটির দিকে পানি দিন।"
            )
        elif context.soil_moisture == "dry" and data.crop == "aman":
            intros["irrigation"] += (
                " আমনের জাত ও বৃদ্ধির ধাপ মিলিয়ে মাঠের পানির অবস্থা স্থানীয় কৃষি কর্মকর্তার সঙ্গে যাচাই করুন।"
            )
        elif context.soil_moisture == "dry":
            intros["irrigation"] += " আলুর জমির পরিমিত আর্দ্রতা বজায় রাখার প্রয়োজন স্থানীয়ভাবে যাচাই করুন।"
    if data.crop != "tomato":
        intros["season"] = "নির্বাচিত ফসলের জাত, বৃদ্ধির ধাপ ও আঞ্চলিক মৌসুম মিলিয়ে দেখুন।"
        intros["temperature"] = "তাপমাত্রার প্রেক্ষাপটের সঙ্গে ফসলের বৃদ্ধির ধাপ মিলিয়ে দেখুন।"
        clarifications.pop("temperature", None)
    if data.crop == "aman":
        intros["waterlogging"] = "আমনের পানির ব্যবস্থাপনা টমেটোর মতো নয়; ধাপ ও মাঠের অবস্থা মিলিয়ে দেখুন।"
    if data.crop == "potato":
        intros["waterlogging"] = (
            "আলুর জমিতে পানি জমে থাকলে আগে পানি নিষ্কাশনের ব্যবস্থা দেখুন। এটি রোগ নির্ণয় নয়; পানি থেকে গেলে স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন।"
        )
    ids = {sid for c in cards for sid in c["source_ids"]}
    log.info(
        "assistant_complete mode=%s elapsed_ms=%d", ai.mode, (time.monotonic() - started) * 1000
    )
    return ChatResult(
        status="answered",
        topic=topic,
        answer_bn=intros[topic],
        clarification_bn=clarifications.get(topic),
        advice=cards,
        sources=[s for s in kb["sources"] if s["id"] in ids],
        weather=weather,
        ai=ai,
        context_used=used,
        context=context,
    )
