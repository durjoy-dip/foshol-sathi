import asyncio
import json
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
    return kb


async def advise(data, settings):
    kb = load_knowledge()
    # Deterministic, auditable retrieval. Never labelled as model inference.
    candidates = [c for c in kb["cards"] if set(c["symptoms"]) & set(data.symptoms)]
    candidates.sort(key=lambda c: (-len(set(c["symptoms"]) & set(data.symptoms)), c["id"]))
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
                message_bn="AI আপনার বলা লক্ষণ অনুযায়ী উৎসভিত্তিক সতর্কতা বেছে দিয়েছে; রোগ নির্ণয় করেনি।",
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
                candidates = await asyncio.to_thread(local_model.rank, data.symptoms, candidates)
                ai = AIStatus(
                    mode="ai_selection",
                    method="local_reranking",
                    reason="completed",
                    model=f"{local_model.LOCK['repo']}@{local_model.LOCK['revision']}",
                    message_bn="স্থানীয় AI আপনার বলা লক্ষণ অনুযায়ী উৎসভিত্তিক সতর্কতা সাজিয়েছে; রোগ নির্ণয় করেনি।",
                )
            except (OSError, ValueError, RuntimeError, ImportError):
                ai = AIStatus(
                    mode="source_lookup",
                    reason="provider_failed",
                    message_bn="স্থানীয় AI চালানো যায়নি। উৎসভিত্তিক তালিকা দেখানো হচ্ছে।",
                )
    source_ids = {sid for c in candidates for sid in c["source_ids"]}
    return kb, candidates, [s for s in kb["sources"] if s["id"] in source_ids], ai
