"""Predefined multi-crop engineering comparison; fixtures are not field outcomes."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.api.advisory import advise
from services.api.assistant import ChatInput, answer
from services.api.main import Settings
from services.api.schemas import Input, Weather
from services.api.weather import forecast


async def main():
    rows = []
    cases = json.loads(Path("reports/phase85/cases.json").read_text())
    for crop, stage, condition, district in cases["matrix"]:
        d = Input(crop=crop, growth_stage=stage, district_id=district, symptoms=[])
        w = (
            Weather(status="unavailable")
            if condition == "unavailable"
            else Weather(status="available", precipitation_mm=5 if condition == "rain" else 0)
        )
        row = {"crop": crop, "stage": stage, "weather_fixture": condition, "district": district}
        for mode in ["lookup", "ai"]:
            t = time.perf_counter()
            _, cards, sources, ai = await advise(d, Settings(local_ai=mode == "ai"), w)
            row[mode] = {
                "ids": [c["id"] for c in cards],
                "mode": ai.mode,
                "seconds": time.perf_counter() - t,
                "crop_valid": all(c.get("crop", "tomato") == crop for c in cards),
                "sources_valid": all(
                    set(c["source_ids"]) <= {s["id"] for s in sources} for c in cards
                ),
            }
        rows.append(row)
    assistant_rows = []
    for case in cases["assistant_matrix"]:
        row = dict(case)
        data = ChatInput(crop=case["crop"], question=case["question"], district_id=case["district"])
        for mode in ["lookup", "ai"]:
            start = time.perf_counter()
            result = await answer(
                data,
                Settings(local_ai=mode == "ai"),
                weather_override=Weather(status="available", precipitation_mm=5),
            )
            row[mode] = {
                "status": result.status,
                "ids": [c.id for c in result.advice],
                "mode": result.ai.mode,
                "seconds": time.perf_counter() - start,
                "crop_valid": all(c.crop == data.crop for c in result.advice),
                "sources_valid": all(
                    set(c.source_ids) <= {s.id for s in result.sources} for c in result.advice
                ),
                "clarification": result.clarification_bn,
            }
        assistant_rows.append(row)
    regressions = []
    for crop in ["tomato", "aman", "potato"]:
        a = await answer(
            ChatInput(question="সেচ কখন দেব", crop=crop, district_id="dhaka"),
            Settings(local_ai=True),
        )
        b = await answer(
            ChatInput(question="মাটি এখন শুকনো", crop=crop, district_id="dhaka", context=a.context),
            Settings(local_ai=True),
        )
        regressions.append(
            {
                "crop": crop,
                "initial_clarification": a.clarification_bn,
                "reply_clarification": b.clarification_bn,
                "soil": b.context.soil_moisture,
                "ai_mode": b.ai.mode,
            }
        )
    live = []
    for d in ["dhaka", "rajshahi", "sylhet"]:
        w = await forecast(d)
        live.append({"district": d, "weather": w.model_dump()})
    Path("reports/phase85/verification.json").write_text(
        json.dumps(
            {
                "kind": "Actual local AI, fixture-weather structural comparison, separate actual MET outlooks; no agronomic efficacy claim",
                "cases": rows,
                "assistant_cases": assistant_rows,
                "soil_reply_regressions": regressions,
                "live_weather": live,
                "ai_advantage": "not established",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    print(
        "cases",
        len(rows),
        "AI executed",
        sum(r["ai"]["mode"] == "ai_selection" for r in rows),
        "all crop/source valid",
        all(r[m]["crop_valid"] and r[m]["sources_valid"] for r in rows for m in ["lookup", "ai"]),
    )
    print("soil regressions", regressions)
    print(
        "live",
        [(r["district"], r["weather"]["status"], len(r["weather"]["periods"])) for r in live],
    )


asyncio.run(main())
