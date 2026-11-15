# Phase 8.5 — multi-crop climate adaptation

Implemented and verified locally on 2026-11-15. Climate Smart Farming remains the
proposed primary challenge; no organizer approval is implied. No new model,
training, database, paid service, public deployment, commit or push.

## Working scope

The main workflow is district → crop → growth stage (including “জানি না”) →
optional observations → validated forecast → source-backed Bangla action plan.
It works without symptoms. Actions are grouped as “এখন যা করবেন”, “আগামী দিনের
প্রস্তুতি” and “যে বিষয়গুলো খেয়াল রাখবেন”; empty groups are omitted. Each action
shows its applicability and source. No weather-derived irrigation prescription,
disease conclusion, chemical dose or risk score is produced.

`services/api/registry.py` is the canonical typed crop/stage registry. The frontend
uses its generated TypeScript contract and `/api/v1/options`; all views share crop,
stage and district in memory. Unknown/incompatible API stages and crop-incompatible
symptoms are rejected. Crop changes reset stage, observations and results. Late
responses from a previous context cannot repopulate a new crop's results.

| Crop | Growth-stage choices besides unknown | Verified advisory scope |
|---|---|---|
| Tomato / টমেটো | Seedling/transplant, vegetative, flower/fruit, harvest | Existing water, wet-foliage, cultural precautions and narrow assistant topics; seedling selection adds transplant care |
| Aman / আমন ধান | Seedbed/transplant, tillering, heading/flowering, grain, maturity/harvest | Three water/stage/season-scope records; heading/flowering adds water-deficiency monitoring |
| Potato / আলু | Germination/seedling, vegetative, tuber formation/bulking, maturity/harvest | Four moisture/rain/temperature/season records; tuber stage adds temperature-context precaution |

Stage selection does not imply that every question at that stage is supported.
Aman is not generic all-season rice. No Aus/Boro schedules are transferred.
Aman/potato harvest timing and disease causes are unsupported. Detailed varieties,
fertiliser plans and numerical agronomic thresholds remain outside this MVP.

Supporting views:
- `/#/assistant`: crop-specific conversational retrieval, citations, AI/fallback
  status and bounded structured soil-moisture context. “মাটি এখন শুকনো” is
  acknowledged without asking wet/dry again. Changing crop/district resets context;
  the frontend also resets on stage changes. Known unrelated questions are
  distinguished from unsupported agriculture; the lexicon is limited.
- `/#/health`: optional observations and sourced precautions, never diagnosis.
  Tomato retains six choices. Aman/potato deliberately expose only standing water
  and unsure; symptom-specific disease advice lacks sufficient evidence.
- `/#/calendar`: official BAMIS Dhaka-region seasonal spans, stages and source
  links. Selected district does not change the documented calendar region. No
  farm planting date, harvest date or inferred current stage is generated.

## Sources and reuse

Seven new canonical crop records supplement the existing five climate precautions
and nine tomato assistant records in `content/knowledge.json`. Each new record
carries crop, topics, stages, weather conditions, evidence, source IDs and review
status. Titles/URLs/checking dates resolve through canonical source records.
Original Bangla summaries are used; no source photographs/full publications copied.
Human agricultural/Bangla review and farmer usability testing remain pending.

- [BAMIS / DAE Aman](https://www.bamis.gov.bd/crops/view/74): water management
  varies with crop/soil/season; heading/flowering sensitivity. The Aman-labelled
  page includes general rice material; no numerical schedules are transferred.
- [BAMIS / DAE potato](https://www.bamis.gov.bd/crops/view/52): moderate soil
  moisture, adverse wet/dry changes and temperature context. No thresholds copied.
- Existing [BAMIS tomato](https://www.bamis.gov.bd/crops/view/13),
  [Maryland Extension](https://extension.umd.edu/resource/bacterial-diseases-tomato)
  and [Minnesota Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-tomatoes)
  scopes remain from Phase 8. Minnesota seasonal dates are not used in Bangladesh.
- Regional stage/season references: [Rabi tomato](https://www.bamis.gov.bd/calendar/1/13/9/),
  [Aman](https://www.bamis.gov.bd/calendar/1/74/9/),
  [potato](https://www.bamis.gov.bd/calendar/1/52/9/).
  Official linked PDF references inspected:
  https://www.bamis.gov.bd/res/public/calendars/2023/03/16/26455.pdf,
  https://www.bamis.gov.bd/res/public/calendars/2019/08/04/4333.pdf,
  https://www.bamis.gov.bd/res/public/calendars/2019/11/14/8853.pdf.
  Their general Dhaka spans are September–February, June–November and
  October–January respectively. These spans describe regional crop progression,
  not exact planting windows. Stages are grouped into understandable selectors.
  Links and selected factual summaries do not imply an open licence for full PDFs.

A BRRI water-management PDF candidate failed retrieval and was not used. Optional
NASA POWER climatology was deferred; no historical climate/trend dataset is added.

## District coverage and provenance

The local registry contains **64 unique districts**, with Bangla alphabetical
selection and search. Source:
https://github.com/nuhil/bangladesh-geocode (districts/districts.json), publisher
MIT, Copyright (c) 2014 Nuhil Mehdy. The full notice is retained in
`content/locations-LICENSE.txt`. Source SHA-256 and point provenance are in
`content/locations.json`.

The publisher describes DC-office reference coordinates with mixed government,
Wikipedia and Google Maps upstream provenance. No independent survey, upstream
rights certification, boundary containment or claimed metre accuracy was established.
All rows were structurally checked for unique identifiers, finite numbers and
Bangladesh geographic bounds. Dhaka/Rajshahi retain the separately checked GeoNames
city reference points from Phase 7. These are coarse reference forecasts, not
centroids, all-farm measurements or certified nationwide forecast accuracy.
Actual MET integration checks covered **Dhaka, Rajshahi and Sylhet**, not all 64
simultaneously. Changing selection fetches only that district, reusing its cache.

## Weather semantics and compliance

The existing authorized MET Norway integration, legitimate identifying contact in
ignored `.env`, CC BY 4.0 attribution, persistent three-hour/Expires cache,
conditional requests, 403 block, 429 backoff, size bounds and deadlines are retained.
One Uvicorn worker is required. No private questions, photos or farm coordinates
are sent to MET. Do not print the contact configuration or clear cache to evade limits.

The outlook starts at the next whole UTC hour, with up to three non-overlapping
24-hour windows. Available one-hour precipitation intervals are preferred; whole
six-hour intervals are used only when they fit the window. They are never divided
or double-counted. Gaps or unfit intervals truncate coverage and mark it partial.
Missing instantaneous temperature/humidity remain unknown; ranges reflect available
forecast samples. Retrieval, provider update and forecast-valid times remain distinct.
The UI displays Asia/Dhaka local times and exact period boundaries.

Observed genuine forecasts for the three tested locations returned **24h + 24h +
23h**, with the last period explicitly partial. Do not advertise three guaranteed
complete days. Rain in later available windows can select preparation guidance,
while reported standing water takes priority even under dry forecasts. Aman water
management never inherits tomato drainage rules. An unavailable forecast remains
unknown; a dry forecast never establishes irrigation need.

“আগামীকাল” assistant questions request the next Bangladesh calendar day
(midnight-to-midnight), using the same cached payload; later-day rain does not become
rain on the requested day. This differs from the main next-24-hours interval.

## AI, comparison and measured evidence

The same pinned local FLAN-T5-small checkpoint receives actual crop/stage,
observations, district, retrieved evidence and verified weather periods. It ranks
canonical English actions; only reviewed-source Bangla templates leave the service.
This is constrained retrieval/reranking, not unrestricted generative RAG. Its
10-second deadline and one-outstanding-job guard remain; timeout does not kill the
worker thread, and new calls fall back while that job runs. Conversations remain
bounded and transient; no private content is logged.

New evidence is isolated in `reports/phase85/`:
- `cases.json`: predefined 36-case climate matrix (3 crops × 2 stages × rain/dry/
  unavailable fixtures × 2 districts), assistant cases and regression scope.
- `verification.json`: 36 actual local-AI comparisons, 12 assistant comparisons,
  three actual dry-soil follow-ups and separate genuine MET forecast metadata.
- `browser.json` and browser text logs: fresh-process browser checks, actual AI
  and explicit lookup mode. Forecast fixtures are labelled test data.
- `tests.json`: final checks, limitations and protected-history hash receipt.

All 36 climate comparisons executed AI, retained crop/source linkage and produced
**the same final order as lookup**. AI median/max latency was approximately
**0.172 / 3.032 seconds**, including initialization in the maximum. Of 12 assistant
cases, 10 answered with actual AI and two correctly abstained (Aman/potato harvest
timing). Nine total orders matched lookup, three differed. No expert relevance labels
exist: changed ordering is neither proven better nor proven worse. No AI advantage
or agricultural efficacy is established. Source checks are structural, not expert
validation or measured farmer outcomes.

Final verification: **150 Python tests**, **31 browser checks**, production build,
Ruff and exported OpenAPI consistency pass. Browsers cover 360/390/440/768/1360 px,
all three crops, crop-calendar context, optional health guidance, soil clarification,
late-response scope isolation, fixture weather, network recovery and lookup fallback.
Mobile screenshots were inspected. Earlier checks found an ambiguous navigation test
locator and a TypeScript optional-source guard; both were fixed. An existing copy
regression assertion also caught wording drift and was restored without weakening
its test. An older process on 8000 served an incompatible API; QA used isolated 8765
and did not terminate the unrelated process. Historical report/manifests hashes were
checked unchanged; no classifiers or reserved-image inference were run.

## Run and reproduce

From `/home/spidey/foshol-sathi`, using existing dependencies/checkpoint:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8765 --no-access-log
```

Open http://127.0.0.1:8765. Existing ignored `.env` supplies previously accepted MET
configuration; no new permission/contact is needed in this workspace. Fresh setups
must accept the provider terms and supply their own real contact. Keep one worker.
The fallback can be demonstrated by stopping your own process and restarting with:

```bash
rtk proxy env ADVISORY_AI_MODE=lookup .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8765 --no-access-log
```

Verification:
```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/verify_phase85.py
# Stop your own server on 8765 first; the script manages fresh processes:
rtk proxy .venv/bin/python scripts/verify_phase85_browser.py
rtk proxy .venv/bin/ruff check services tests scripts/verify_phase85.py scripts/verify_phase85_browser.py
rtk proxy npm --prefix apps/web run build
```

The browser script leaves rate limits enabled and restarts its own process between
groups. Do not rerun Phase 6/7/8 verification scripts; they overwrite history.
API additions: crop/stage fields, typed `/api/v1/crops`, regional
`/api/v1/calendar/{crop}`, bounded assistant context and weather periods. Current
OpenAPI and generated TS types are `docs/openapi.json` and `apps/web/src/api-schema.d.ts`.

## Reproducible demonstration (about 90 seconds)

1. Select Dhaka → tomato → “জানি না”, leave symptoms closed. Submit. Show actual
   forecast periods/timestamps and moisture/rain precautions appropriate to those
   actual values. Do not narrate fixture rain as current weather.
2. Switch to Aman and heading/flowering. Submit. Show the Aman source and
   stage-specific water monitoring; no tomato drainage claim should appear.
3. Switch to potato → tuber formation. Submit. Show moisture and tuber-stage
   temperature context, with no inferred irrigation need or damage diagnosis.
4. Open কৃষি সহায়ক; ask “সেচ কখন দেব”, then “মাটি এখন শুকনো”. The observation is
   acknowledged and the same wet/dry question is not repeated. Change crop to show
   context reset. Open the calendar and explain its explicit Dhaka regional scope.
5. Optional health view: report standing water; show sourced precautions and
   no-diagnosis/referral wording. Aman/potato symptom coverage is deliberately limited.

Remaining manual actions: agricultural/Bangla expert review, farmer usability testing,
independent geographic/provenance review before stronger accuracy/reuse claims and
organizer confirmation of the proposed challenge registration. No measured yield,
loss reduction, long-term climate prediction, farmer impact or disease diagnosis
can be claimed. The live local workflow itself is verified.
