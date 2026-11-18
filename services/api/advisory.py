import asyncio
import json
import logging
import threading
import time
from concurrent.futures import Future

_job = None
_job_lock = threading.Lock()
INFERENCE_DEADLINE = 10
log = logging.getLogger(__name__)


async def bounded_rank(observations, cards, context):
    global _job
    from services.api import local_model

    with _job_lock:
        if _job is not None and not _job.done():
            raise RuntimeError("inference_busy")
        job = Future()
        _job = job

        def work():
            try:
                job.set_result(local_model.rank(observations, cards, context))
            except Exception as exc:  # noqa: BLE001
                job.set_exception(exc)

        threading.Thread(target=work, daemon=True, name="advisory-inference").start()
    # A request deadline ends the wait. The worker owns the slot until rank returns.
    return await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(job)), INFERENCE_DEADLINE)


from pathlib import Path

import httpx

from services.api.schemas import DISTRICTS, SYMPTOMS, AIStatus

KB_PATH = Path(__file__).resolve().parents[2] / "content" / "knowledge.json"


def load_knowledge():
    kb = json.loads(KB_PATH.read_text())
    sources = {s["id"] for s in kb["sources"]}
    if len({c["id"] for c in kb["cards"]}) != len(kb["cards"]):
        raise ValueError("Duplicate knowledge IDs")
    for card in kb["cards"]:
        if not card["source_ids"] or not set(card["source_ids"]) <= sources:
            raise ValueError("Ungrounded knowledge card")
    records = kb.get("assistant_records", []) + kb.get("crop_records", [])
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("Duplicate assistant knowledge IDs")
    for r in records:
        if (
            not r["source_ids"]
            or not set(r["source_ids"]) <= sources
            or not all(
                r.get(k) for k in ["topic", "crop", "evidence", "conditions", "review_status"]
            )
        ):
            raise ValueError("Ungrounded assistant knowledge")
    return kb


async def advise(data, settings, weather=None):
    if data.crop != "tomato":
        from services.api.crop_advisory import crop_advise

        return await crop_advise(data, settings, weather)
    started = time.monotonic()
    kb = load_knowledge()
    # Deterministic, auditable retrieval. Never labelled as model inference.
    candidates = [c for c in kb["cards"] if set(c["symptoms"]) & set(data.symptoms)]
    candidates.sort(key=lambda c: (-len(set(c["symptoms"]) & set(data.symptoms)), c["id"]))
    rainy = weather is not None and weather.rain_in_outlook()
    ids = {c["id"] for c in candidates}
    ids.add("drainage" if rainy or "waterlogged" in data.symptoms else "soil-moisture")
    if rainy:
        ids.add("wet-foliage")
    candidates = [c for c in kb["cards"] if c["id"] in ids]
    sources_by_id = {s["id"]: s for s in kb["sources"]}
    candidates = [
        dict(c, evidence=" ".join(sources_by_id[i]["passage"] for i in c["source_ids"]))
        for c in candidates
    ]
    context = {
        "crop": data.crop,
        "growth_stage": data.growth_stage,
        "district": data.district_id,
        "weather": weather.model_dump() if weather else {"status": "unknown"},
    }
    if data.growth_stage == "seedling":
        c = dict(next(r for r in kb["assistant_records"] if r["id"] == "transplant-care"))
        candidates.append(c)
    for c in candidates:
        c["crop"] = data.crop
        c["group"] = (
            "now"
            if c["id"] == "drainage" and "waterlogged" in data.symptoms
            else "prepare"
            if rainy
            else "watch"
        )
        if c["id"] == "drainage":
            c["applicability_bn"] = (
                "আপনি জমিতে পানি জমার কথা জানিয়েছেন; বৃষ্টিহীন পূর্বাভাসেও এটি আগে দেখুন।"
                if "waterlogged" in data.symptoms
                else "দেখানো সময়কালগুলোর মধ্যে বৃষ্টির পূর্বাভাস আছে; সময়গুলো মিলিয়ে নিষ্কাশনের পথ পরীক্ষা করুন, পানি জমেছে ধরে নেবেন না।"
                if rainy
                else "শুধু পানি জমে থাকলে এই করণীয় প্রযোজ্য; লক্ষণ থেকে জলাবদ্ধতা নিশ্চিত নয়।"
            )
        elif c["id"] == "soil-moisture":
            c["applicability_bn"] = (
                "এই সময়ে বৃষ্টি ধরা পড়েনি; মাঠের মাটি শুকনো কি না নিজে দেখুন।"
                if weather and weather.status == "available"
                else "পূর্বাভাস অজানা; মাঠের মাটি দেখে সিদ্ধান্ত নিন।"
            )
        elif rainy and c["id"] == "wet-foliage":
            c["applicability_bn"] = (
                "দেখানো সময়কালগুলোর মধ্যে বৃষ্টির পূর্বাভাস আছে; পাতা সত্যিই ভেজা থাকলেই শুকানো পর্যন্ত অপেক্ষা করুন।"
            )
        else:
            c["applicability_bn"] = (
                "আপনার পর্যবেক্ষণের জন্য সাধারণ শর্তসাপেক্ষ সতর্কতা; রোগ বা সেচের প্রয়োজন নিশ্চিত নয়।"
            )

    ai = AIStatus(
        mode="source_lookup",
        reason="not_configured",
        message_bn="উৎসভিত্তিক নির্দেশনা দেখানো হচ্ছে; AI মডেল দিয়ে পরামর্শ তৈরি হয়নি।",
    )
    if settings.ollama_model:
        try:
            schema = {
                "type": "object",
                "properties": {
                    "advice_ids": {
                        "type": "array",
                        "items": {"type": "string", "enum": [c["id"] for c in candidates]},
                        "minItems": 1,
                        "uniqueItems": True,
                    }
                },
                "required": ["advice_ids"],
                "additionalProperties": False,
            }
            async with (
                asyncio.timeout(20),
                httpx.AsyncClient(timeout=20, trust_env=False) as client,
                client.stream(
                    "POST",
                    settings.ollama_url + "/api/chat",
                    json={
                        "model": settings.ollama_model,
                        "stream": False,
                        "format": schema,
                        "options": {"temperature": 0},
                        "messages": [
                            {
                                "role": "system",
                                "content": "Select relevant general precautions from supplied IDs only. Never diagnose, reassure health, or add treatments. Return advice_ids JSON only.",
                            },
                            {
                                "role": "user",
                                "content": json.dumps(
                                    {
                                        "crop": "tomato",
                                        "observations": [SYMPTOMS[s] for s in data.symptoms],
                                        "district": DISTRICTS[data.district_id][0]
                                        if data.district_id
                                        else None,
                                        "knowledge": candidates,
                                        "weather": context["weather"],
                                    },
                                    ensure_ascii=False,
                                ),
                            },
                        ],
                    },
                ) as r,
            ):
                r.raise_for_status()
                raw = bytearray()
                async for chunk in r.aiter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 65536:
                        raise ValueError("Provider response too large")
            payload = json.loads(raw)
            if (
                not isinstance(payload, dict)
                or payload.get("done") is not True
                or payload.get("model") != settings.ollama_model
            ):
                raise ValueError("Incomplete or mismatched model response")
            selected = json.loads(payload["message"]["content"])
            if not isinstance(selected, dict):
                raise TypeError("Expected a structured selection")
            ids = selected.get("advice_ids")
            allowed = {c["id"] for c in candidates}
            if (
                set(selected) != {"advice_ids"}
                or not isinstance(ids, list)
                or not ids
                or any(not isinstance(i, str) or i not in allowed for i in ids)
                or len(set(ids)) != len(ids)
            ):
                raise ValueError("Ungrounded AI output")
            # Only verbatim vetted cards can leave the service; no raw model prose.
            candidates = [next(c for c in candidates if c["id"] == i) for i in ids]
            ai = AIStatus(
                mode="ai_selection",
                method="ollama_selection",
                reason="completed",
                model=settings.ollama_model,
                message_bn="AI পাওয়া পূর্বাভাস ও জমির তথ্য থেকে উৎসভিত্তিক করণীয় বেছে দিয়েছে।",
            )
        except (httpx.HTTPError, ValueError, KeyError, TypeError, TimeoutError):
            ai = AIStatus(
                mode="source_lookup",
                reason="provider_failed",
                message_bn="AI সেবা পাওয়া যায়নি বা উত্তর যাচাই করা যায়নি। উৎসভিত্তিক নির্দেশনা দেখানো হচ্ছে।",
            )
    elif settings.local_ai:
        from services.api import local_model

        if local_model.available():
            try:
                candidates = await bounded_rank(data.symptoms, candidates, context)
                ai = AIStatus(
                    mode="ai_selection",
                    method="local_reranking",
                    reason="completed",
                    model=f"{local_model.LOCK['repo']}@{local_model.LOCK['revision']}",
                    message_bn="স্থানীয় AI পাওয়া পূর্বাভাস ও জমির তথ্য থেকে উৎসভিত্তিক করণীয় সাজিয়েছে।",
                )
            except (OSError, ValueError, RuntimeError, ImportError, TimeoutError):
                log.warning("local_inference_unavailable")
                ai = AIStatus(
                    mode="source_lookup",
                    reason="provider_failed",
                    message_bn="স্থানীয় AI চালানো যায়নি। উৎসভিত্তিক তালিকা দেখানো হচ্ছে।",
                )
    # Explicit safety priority; never delegate standing-water urgency to language likelihood.
    if "waterlogged" in data.symptoms or rainy:
        if not any(c["id"] == "drainage" for c in candidates):
            c = dict(next(c for c in kb["cards"] if c["id"] == "drainage"))
            c["applicability_bn"] = (
                "আপনার পর্যবেক্ষণ বা বৃষ্টির পূর্বাভাসের কারণে নিষ্কাশন পরীক্ষা করুন; জলাবদ্ধতা ধরে নেওয়া হয়নি।"
            )
            candidates.insert(0, c)
        candidates.sort(key=lambda c: c["id"] != "drainage")
    log.info(
        "advisory_complete mode=%s elapsed_ms=%d", ai.mode, (time.monotonic() - started) * 1000
    )
    source_ids = {sid for c in candidates for sid in c["source_ids"]}
    return kb, candidates, [s for s in kb["sources"] if s["id"] in source_ids], ai
