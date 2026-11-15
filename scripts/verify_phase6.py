"""Actual local model vs lookup; fixture forecasts are NOT live weather."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.api.advisory import advise
from services.api.main import Settings
from services.api.schemas import Input, Weather


async def main():
    cases = json.loads(Path("reports/phase6/matrix.json").read_text())["cases"]
    results = []
    for case in cases:
        w = (
            Weather(status="unavailable")
            if case["weather"] == "unavailable"
            else Weather(status="available", precipitation_mm=5 if case["weather"] == "rain" else 0)
        )
        data = Input(crop="tomato", symptoms=case["symptoms"], district_id=case["district_id"])
        row = dict(case)
        for mode in ["lookup", "ai"]:
            t = time.perf_counter()
            _, cards, sources, ai = await advise(data, Settings(local_ai=mode == "ai"), w)
            ids = [c["id"] for c in cards]
            violation = int(
                (case["weather"] == "rain" or "waterlogged" in data.symptoms)
                and ids[0] != "drainage"
            )
            row[mode] = {
                "ids": ids,
                "seconds": time.perf_counter() - t,
                "mode": ai.mode,
                "applicability_violations": violation,
                "sources_valid": all(
                    set(c["source_ids"]) <= {s["id"] for s in sources} for c in cards
                ),
            }
        row["same_order"] = row["lookup"]["ids"] == row["ai"]["ids"]
        results.append(row)
    Path("reports/phase6/comparison.json").write_text(
        json.dumps(
            {
                "kind": "Fixture weather; structural engineering checks, NOT agronomic validation",
                "results": results,
                "unchanged_order": sum(r["same_order"] for r in results),
                "ai_advantage": "Not established; no human relevance ground truth",
            },
            indent=2,
        )
    )
    print(
        "cases",
        len(results),
        "unchanged",
        sum(r["same_order"] for r in results),
        "AI completed",
        sum(r["ai"]["mode"] == "ai_selection" for r in results),
    )


asyncio.run(main())
