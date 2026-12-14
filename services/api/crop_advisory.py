"""Crop-scoped canonical retrieval. No tomato rules transfer to rice/potato."""

from services.api.registry import CROPS
from services.api.schemas import AIStatus


def select_records(kb, crop, stage, weather, topic=None, include_outlook=False, observations=()):
    condition = (
        "rain"
        if weather
        and weather.status == "available"
        and (weather.rain_in_outlook() if include_outlook else (weather.precipitation_mm or 0) > 0)
        else "dry"
        if weather and weather.status == "available"
        else "unknown"
    )
    return [
        dict(r)
        for r in kb["crop_records"]
        if r["crop"] == crop
        and ("*" in r["stages"] or stage in r["stages"])
        and condition in r["conditions"]
        and (topic is None or topic in r["topics"])
        and (
            not r.get("requires_standing_water")
            or "waterlogged" in observations
            or topic == "waterlogging"
        )
    ]


async def crop_advise(data, settings, weather):
    from services.api import local_model
    from services.api.advisory import bounded_rank, load_knowledge

    kb = load_knowledge()
    cards = select_records(
        kb, data.crop, data.growth_stage, weather, include_outlook=True, observations=data.symptoms
    )
    ai = AIStatus(
        mode="source_lookup", reason="not_configured", message_bn="উৎসভিত্তিক করণীয়; AI চালানো হয়নি।"
    )
    for c in cards:
        reported_water = "waterlogged" in data.symptoms
        rainy = weather and weather.rain_in_outlook()
        context_bn = (
            "আপনি মাঠে পানি জমার কথা বলেছেন; বৃষ্টিহীন পূর্বাভাসেও এই পর্যবেক্ষণ আগে দেখুন।"
            if reported_water
            else "দেখানো পূর্বাভাসের কোনো সময়কালে বৃষ্টি আছে; সময়গুলো মিলিয়ে পরে মাঠের পানির অবস্থা যাচাই করুন, পানি জমেছে ধরে নেবেন না।"
            if rainy
            else "এই সময়ের পূর্বাভাসে বৃষ্টি নেই; এতে মাটি শুকনো বা সেচ দরকার প্রমাণ হয় না।"
            if weather and weather.status == "available"
            else "পূর্বাভাস অজানা; মাঠের পানির অবস্থা দেখে সিদ্ধান্ত নিন।"
        )
        c["applicability_bn"] = (
            f"{CROPS[data.crop]['label_bn']} · {CROPS[data.crop]['stages'][data.growth_stage]}: {context_bn}"
        )
        if c["id"] in {"aman-water", "potato-moisture"}:
            c["group"] = "now" if reported_water else "prepare" if rainy else "watch"
    if settings.local_ai and len(cards) == 1:
        ai = AIStatus(
            mode="source_lookup",
            reason="single_candidate",
            message_bn="একটি প্রযোজ্য করণীয় পাওয়া গেছে। AI দিয়ে সাজানোর প্রয়োজন হয়নি।",
        )
    elif settings.local_ai and cards and local_model.available():
        try:
            ranked = await bounded_rank(
                data.symptoms,
                cards,
                {
                    "crop": data.crop,
                    "growth_stage": data.growth_stage,
                    "district": data.district_id,
                    "weather": weather.model_dump() if weather else {"status": "unknown"},
                },
            )
            lookup = {c["id"]: c for c in cards}
            if len(ranked) != len(cards) or {r["id"] for r in ranked} != set(lookup):
                raise ValueError("invalid ranking")
            cards = [lookup[r["id"]] for r in ranked]
            ai = AIStatus(
                mode="ai_selection",
                method="local_reranking",
                reason="completed",
                model=local_model.LOCK["repo"] + "@" + local_model.LOCK["revision"],
                message_bn="স্থানীয় AI এই ফসলের তথ্যসূত্রের করণীয় সাজিয়েছে; নতুন কৃষি নির্দেশ তৈরি করেনি।",
            )
        except (OSError, ValueError, RuntimeError, ImportError, TimeoutError, KeyError, TypeError):
            ai = AIStatus(
                mode="source_lookup",
                reason="provider_failed",
                message_bn="AI পাওয়া যায়নি; উৎসভিত্তিক করণীয় দেখানো হচ্ছে।",
            )
    ids = {s for c in cards for s in c["source_ids"]}
    if "waterlogged" in data.symptoms:
        priority = "aman-water" if data.crop == "aman" else "potato-waterlogging"
        cards.sort(key=lambda c: c["id"] != priority)
    return kb, cards, [s for s in kb["sources"] if s["id"] in ids], ai
