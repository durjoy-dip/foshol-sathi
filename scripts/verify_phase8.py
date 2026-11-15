"""Compare predefined public test questions; no private conversation capture."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.api.assistant import ChatInput, answer
from services.api.main import Settings
from services.api.schemas import Weather
from services.api.weather import forecast


async def main():
    settings = Settings.from_env()
    results = []
    cases = json.loads(Path("reports/phase8/cases.json").read_text())["cases"]
    live = await forecast("dhaka") if settings.weather_enabled else Weather(status="disabled")
    for case in cases:
        data = ChatInput(question=case["question"], district_id="dhaka")
        row = dict(case)
        for mode in ["lookup", "ai"]:
            cfg = Settings(local_ai=mode == "ai", weather_enabled=settings.weather_enabled)
            start = time.perf_counter()
            r = await answer(data, cfg, weather_override=live)
            row[mode] = {
                "topic": r.topic,
                "status": r.status,
                "ids": [c.id for c in r.advice],
                "source_ids": [s.id for s in r.sources],
                "mode": r.ai.mode,
                "reason": r.ai.reason,
                "seconds": time.perf_counter() - start,
                "topic_matches": r.topic == case["expected_topic"],
                "sources_valid": all(
                    set(a.source_ids) <= {s.id for s in r.sources} for a in r.advice
                ),
            }
        row["same_order"] = row["ai"]["ids"] == row["lookup"]["ids"]
        results.append(row)
    Path("reports/phase8/comparison.json").write_text(
        json.dumps(
            {
                "kind": "Actual local model; predefined engineering relevance labels, NOT agronomic ground truth",
                "weather": live.model_dump(),
                "results": results,
                "ai_advantage": "Not established; ordering differences are not expert relevance gains",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    print(
        "cases",
        len(results),
        "matching topics",
        sum(r["ai"]["topic_matches"] for r in results),
        "AI executed",
        sum(r["ai"]["mode"] == "ai_selection" for r in results),
        "same order",
        sum(r["same_order"] for r in results),
    )


asyncio.run(main())
