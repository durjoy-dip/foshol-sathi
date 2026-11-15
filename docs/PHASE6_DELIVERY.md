# Phase 6 — weather-aware advisory implementation

Proposed primary: Climate Smart Farming; registration change is not organizer-approved.
Crop Guardian is supporting symptom guidance only. Human agronomic review and farmer
usability testing remain unconfirmed. No diagnostic release is approved.

## What works
District-first Bangla workflow, tomato context, supporting observations, collapsed
optional photo validation, forecast status, sourced actions, applicability explanations,
visible review status and real AI/fallback identification. Existing upload security,
visual identity and research evidence are retained.

Weather is fetched BEFORE retrieval. Valid positive rainfall adds the drainage card;
reported standing water or forecast rain pins drainage first. Zero rain never overrides
reported standing water. Other advice remains conditional; rain does not establish
wet foliage, flooding, disease or irrigation need. The pinned FLAN-T5 receives English
observations, district, validated weather context, canonical action text and actual
source excerpts. Displayed output is constrained to knowledge cards/templates.

The 10-second local response deadline shields the underlying Future. A daemon worker
continues after timeout; a process-wide job guard refuses new inference while it runs.
There is no background queue. A permanently stuck worker requires process restart;
requests continue with deterministic lookup. Logs contain mode/error codes/timing only.

## Weather permission and interval
Rechecked https://open-meteo.com/en/terms on 2026-11-15. Free service permits
noncommercial/educational use but excludes commercial products and promotional
activities. Competition promotional-use permission is unresolved. Live weather remains
OFF; no Phase 6 live forecast request was made. Manual action: obtain written provider
confirmation for this competition demonstration, retain it, then explicitly export both
WEATHER_ENABLED=true and WEATHER_TERMS_CONFIRMED=true. Do not set these merely because
the integration exists. Commercial subscription purchase is not authorized.

The adapter requests 25 hourly records. Precipitation is a preceding-hour sum. It skips
current/partial-hour records and sums 23 fully future hours, from the next whole hour
through the endpoint 23 hours later. This is explicitly a defined interval, not a claim
of the next rolling 24 hours. Every hourly step, finite nonnegative amount, mm units,
Asia/Dhaka timezone, UTC offset and coordinates within 0.25 degrees of the requested
reference point are checked. This coarse tolerance is an engineering grid consistency
check, not farm-level geographic accuracy. Retrieval time differs from valid times.
Stream cap 64 KiB; total deadline 4 seconds; HTTP timeout 2 seconds; cache 30 minutes.

## Source scope
Canonical excerpts are in content/knowledge.json:
- Maryland Extension, Management: “Avoid overhead watering and working with plants
  when the foliage is wet.” Source is bacterial-disease management; use only as a
  conditional cultural precaution, never as evidence of the farmer's disease.
- BAMIS tomato, সেচ and আবহাওয়া ও দুর্যোগ: tomato does not tolerate waterlogging;
  excess rainwater should be removed through channels. Exact short Bangla passages
  are retained in the source record. Other page errors/chemical instructions excluded.
URLs: https://extension.umd.edu/resource/bacterial-diseases-tomato and
https://www.bamis.gov.bd/crops/view/13. Human review is pending.

## Verification and comparison
Predefined 24-case matrix: four observations × rain/zero/unavailable × Pirojpur/Rajshahi.
reports/phase6/matrix.json was written before model changes/evaluation.
Fixture weather is test data, never live conditions or agronomic ground truth.
Actual normal-host comparison: 24/24 local model completions; 24/24 same final order
as baseline; zero checked priority violations; all source links resolve to returned
sources. No AI advantage is established, nor can worse agronomic quality be excluded
without expert labels. AI latency 0.084–3.268 seconds, median 0.220 seconds; maximum
includes initialization. Baseline/model timings and every ordering are in comparison.json.
An initial restricted-runtime run timed out and fell back in all 24 cases; normal-host
rerun succeeded. This is a runtime limitation, not evidence of AI quality.

Python suite: 77 passed, including real local inference, new sequence/coordinate/NaN/
context checks and a timeout regression proving the worker remains outstanding.
Frontend production build and Ruff pass. Eight desktop/mobile checks pass in actual AI mode and eight in explicit fallback mode (16 total). Browser checks include explicit forecast fixtures;
fixture tests verify display only, while API tests verify forecast-to-advice influence.
No live weather accuracy, farmer outcomes or agronomic validation is claimed.

## Run locally
From /home/spidey/foshol-sathi (existing environment/checkpoint):

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```
Open http://127.0.0.1:8000. Environment is read from process variables, not .env automatically.
To force fallback, prefix the server command with `env ADVISORY_AI_MODE=lookup`.
No weather permission means the honest disabled status is expected.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/verify_phase6.py
cd apps/web
rtk proxy env EXPECT_AI=1 npm run test:e2e
```
The comparison overwrites only the new Phase 6 comparison artifact. Use normal Ubuntu
execution if sandbox restrictions prevent model or browser operation.

## One-minute demo
0–10s: show weather-aware tomato-care positioning; select Pirojpur.
10–20s: choose standing water; leave photo collapsed and submit.
20–35s: read actual weather status. If disabled, say permission is pending; do not
narrate a live forecast. Show the first drainage action and its applicability reason.
35–45s: open the BAMIS source, review notice and non-diagnosis limitation.
45–60s: show actual AI mode and explain the baseline comparison found no ordering
advantage. A forecast-fixture demonstration must be labelled test data on screen.

May claim: working local AI-assisted sourced advisory, context-sensitive retrieval,
bounded inference, transparent fallback, tested optional forecast integration.
Cannot claim: organizer-approved challenge switch, live weather while disabled,
validated climate resilience, disease detection, field accuracy, expert validation,
farmer adoption, yield/income gains, or model superiority.
