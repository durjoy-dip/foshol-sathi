"""Bounded Bangla conversational retrieval; never unrestricted model prose."""

import logging
import time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from services.api.advisory import bounded_rank, load_knowledge
from services.api.observations import normalize, soil_observation
from services.api.registry import ConversationContext, CropContext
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
    excluded = ["বেগুন", "মরিচ", "গম", "আমগাছ", "ক্রিকেট", "রাজনীতি", "bitcoin", "বোরো", "আউশ"]
    if crop != "aman":
        excluded += ["ধান", "আমন"]
    if crop != "potato":
        excluded += ["আলু"]
    if crop != "tomato":
        excluded += ["টমেটো", "টমাটো"]
    if any(normalize(x) in n for x in excluded):
        return "unsupported"
    for topic, words in TOPICS:
        if topic == "waterlogging" and any(
            normalize(w) in n for w in ["পানি জমেনি", "জল জমেনি", "জলাবদ্ধতা নেই", "পানি আটকে নেই"]
        ):
            continue
        if any(normalize(w) in n for w in words):
            return topic
    return "clarify"


async def answer(data, settings, weather_override=None):
    started = time.monotonic()
    topic = topic_for(data.question, data.crop)
    scope_ok = (
        data.context is not None
        and data.context.crop == data.crop
        and data.context.district_id == data.district_id
    )
    context = (
        data.context.model_copy()
        if scope_ok
        else ConversationContext(crop=data.crop, district_id=data.district_id)
    )
    history = data.history if data.context is None or scope_ok else []
    n = normalize(data.question)
    if topic not in {"unsafe", "unsupported"}:
        observation = soil_observation(
            data.question, allow_short=scope_ok and data.context.topic == "irrigation"
        )
        if observation is not None:
            context.soil_moisture = observation
            if topic in {"clarify", "soil"}:
                topic = "irrigation"
    used = bool(scope_ok and context.soil_moisture != "unknown")
    if topic == "clarify" and any(
        normalize(w) in normalize(data.question)
        for w in ["তারপর", "তাহলে", "সেটা", "আর কী", "কীভাবে", "কখন"]
    ):
        if scope_ok and data.context.topic in {t for t, _ in TOPICS}:
            topic = data.context.topic
            used = True
        for q in reversed(history):
            if topic != "clarify":
                break
            candidate = topic_for(q, data.crop)
            if candidate not in {"clarify", "unsafe", "unsupported"}:
                topic = candidate
                used = True
                break
    context.topic = topic
    ai = AIStatus(
        mode="source_lookup",
        reason="not_configured",
        message_bn="উৎসভিত্তিক উত্তর; AI মডেল চালানো হয়নি।",
    )
    weather = Weather(status="disabled")
    if topic in {"unsafe", "unsupported", "clarify"}:
        kind = (
            "agricultural"
            if any(
                normalize(w) in n
                for w in ["ধান", "আলু", "ফসল", "সেচ", "রোগ", "টমেটো", "বেগুন", "মরিচ", "গম", "আমগাছ"]
            )
            else "unrelated"
        )
        text = {
            "unsafe": "রোগ নিশ্চিত করা, রাসায়নিকের ডোজ বা নিরাপত্তা ভাঙার নির্দেশ দিতে পারি না। স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন.",
            "unsupported": "নির্বাচিত ফসলের এই প্রশ্নে যথেষ্ট যাচাইকৃত তথ্য নেই। ফসল বদলাতে হলে নির্বাচন বদলান; অন্যথায় কৃষি কর্মকর্তার সাহায্য নিন।",
            "clarify": "নির্বাচিত ফসলের কোন বিষয়ে জানতে চান—সেচ, বৃষ্টি, মাটি, মৌসুম বা ফল সংগ্রহ?",
        }[topic]
        if topic == "unsupported" and kind == "unrelated":
            text = "কৃষির বাইরের এই বিষয়ে সহায়তা দিতে পারি না। নির্বাচিত ফসলের যত্ন নিয়ে প্রশ্ন করুন।"
        return ChatResult(
            status=topic,
            topic=topic,
            answer_bn=text,
            weather=weather,
            ai=ai,
            context=context,
            unsupported_kind=kind,
        )
    if topic in {"rain", "temperature"}:
        if weather_override is not None:
            weather = weather_override
        elif settings.weather_enabled:
            from services.api.weather import forecast

            weather = await forecast(
                data.district_id, calendar_day="tomorrow" if "আগামীকাল" in data.question else None
            )
    kb = load_knowledge()
    records = kb["assistant_records"]
    wanted = {
        "waterlogging": ["drainage"],
        "rain": ["drainage", "wet-foliage"],
        "irrigation": ["soil-moisture", "soil-watering"],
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
                        "previous_questions": history[-2:] if used else [],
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
        "symptom": "শুধু হলুদ পাতা বা অন্য লক্ষণ দেখে কারণ নিশ্চিত করা যায় না।",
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
