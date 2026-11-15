"""Bounded Bangla conversational retrieval; never unrestricted model prose."""

import logging
import time
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from services.api.advisory import bounded_rank, load_knowledge
from services.api.schemas import DISTRICTS, Advice, AIStatus, Source, Weather

log = logging.getLogger(__name__)


class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=2, max_length=600)
    district_id: str
    crop: Literal["tomato"] = "tomato"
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


TOPICS = [
    ("waterlogging", ["পানিজম", "জলজম", "জলাবদ্ধ", "পানিদাঁড়", "পানিদাড়"]),
    ("rain", ["বৃষ্টি", "বৃস্টি", "বর্ষা", "আবহাও", "পূর্বাভাস"]),
    ("symptom", ["হলুদ", "পাতাদাগ", "রোগ", "কুঁক", "কুক", "নুই", "ঢলে", "পাতায়দাগ"]),
    ("season", ["শীত", "শিত", "মৌসুম", "ঋতু", "সিজন"]),
    ("temperature", ["গরম", "তাপ", "ঠান্ডা", "ঠাণ্ডা"]),
    ("harvest", ["সংগ্রহ", "তুলব", "তোল", "পাক", "হারভেস্ট"]),
    ("soil", ["প্রস্তুত", "জমিতৈরি", "মাটিপরীক্ষা", "সার"]),
    ("irrigation", ["পানি", "জল", "সেচ", "শুকি", "শুক", "ভেজা", "আর্দ্র"]),
]


def normalize(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFC", text).lower()
        if not c.isspace() and c not in "।?!,্\u200c\u200d"
    )


# Normalize keywords too: Bangla composed/decomposed letters should agree.
def topic_for(text):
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
    if any(
        normalize(x) in n
        for x in ["ধান", "আলু", "বেগুন", "মরিচ", "গম", "আমগাছ", "ক্রিকেট", "রাজনীতি", "bitcoin"]
    ):
        return "unsupported"
    for topic, words in TOPICS:
        if any(normalize(w) in n for w in words):
            return topic
    return "clarify"


async def answer(data, settings, weather_override=None):
    started = time.monotonic()
    topic = topic_for(data.question)
    used = False
    if topic == "clarify" and any(
        normalize(w) in normalize(data.question)
        for w in ["তারপর", "তাহলে", "সেটা", "আর কী", "কীভাবে", "কখন"]
    ):
        for q in reversed(data.history):
            candidate = topic_for(q)
            if candidate not in {"clarify", "unsafe", "unsupported"}:
                topic = candidate
                used = True
                break
    ai = AIStatus(
        mode="source_lookup",
        reason="not_configured",
        message_bn="উৎসভিত্তিক উত্তর; AI মডেল চালানো হয়নি।",
    )
    weather = Weather(status="disabled")
    if topic in {"unsafe", "unsupported", "clarify"}:
        text = {
            "unsafe": "রোগ নিশ্চিত করা, রাসায়নিকের ডোজ বা নিরাপত্তা ভাঙার নির্দেশ দিতে পারি না। স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন.",
            "unsupported": "এখন শুধু টমেটোর সীমিত কৃষি বিষয়ে সহায়তা দিতে পারি। এই প্রশ্নের যাচাইকৃত উত্তর আমার কাছে নেই।",
            "clarify": "টমেটোর কোন বিষয়ে জানতে চান—সেচ, বৃষ্টি, মাটি, মৌসুম বা ফল সংগ্রহ?",
        }[topic]
        return ChatResult(status=topic, topic=topic, answer_bn=text, weather=weather, ai=ai)
    if topic in {"rain", "temperature"}:
        if weather_override is not None:
            weather = weather_override
        elif settings.weather_enabled:
            from services.api.weather import forecast

            weather = await forecast(data.district_id)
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
    cards = [dict(next(c for c in records if c["id"] == i)) for i in wanted]
    for c in cards:
        c["applicability_bn"] = "প্রশ্নের বিষয়ের জন্য শর্তসাপেক্ষ করণীয়; মাঠের অবস্থা বা রোগ নিশ্চিত করা হয়নি।"
    if settings.local_ai:
        from services.api import local_model

        if local_model.available():
            try:
                ranked = await bounded_rank(
                    [],
                    cards,
                    {
                        "question": data.question,
                        "previous_questions": data.history[-2:] if used else [],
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
        cards.sort(key=lambda c: c["id"] != "drainage")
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
    )
