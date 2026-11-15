# Phase 7 — climate-first functional MVP

## Delivered scope
Climate Smart Farming is the proposed primary challenge; no organizer approval is claimed.
District and tomato context work without symptoms. Optional crop-health observations remain
secondary. Photo upload is removed from the public interface; backend upload security tests
and research safeguards remain. Bangla body copy is 16–18 px with generous spacing, stronger
contrast, large controls, reduced hero spacing and no public team/competition branding.

## Weather and configuration
Human acceptance of MET Norway terms and a real contact were supplied in this session.
The ignored .env stores MET_TERMS_ACCEPTED=true, WEATHER_ENABLED=true and MET_CONTACT.
The contact is not recorded in reports or public source. .env mode is 0600. The app loads
only explicitly allowlisted settings from it; exported environment values take precedence.
Fresh setups must obtain human acceptance and supply their own legitimate contact. Never
send placeholder identifiers. Configuration is documented in .env.example.

Terms: https://api.met.no/doc/TermsOfService (revision 2026-11-05).
Locationforecast: https://api.met.no/weatherapi/locationforecast/2.0/documentation
Licence: https://api.met.no/doc/License (CC BY 4.0/NLOD).
User-Agent identifies FosholSathi/0.7 and the operator contact. The browser uses the backend,
so only server IP and district reference coordinates go to the provider. No photos are sent.

Global forecasts update about every six hours; identical requests are spaced at least three
hours apart and until Expires, whichever is later. Ignored disk cache survives fresh process
starts; a lock prevents concurrent duplicate requests. Last-Modified is preserved for
If-Modified-Since revalidation. Cooldown is persisted before every request, including failed
requests. HTTP 429 Retry-After is respected. HTTP 403 stops requests for that location until
an operator resolves the cause; do not remove the block to evade restrictions. One Uvicorn
worker is required; multi-process/distributed cache coordination is outside this MVP.
Requests have a six-second overall deadline, three-second HTTP timeouts and 512 KiB decoded
response limit. Redirects and gzip are supported. Returned coordinates, UTC timestamps,
model age (at most 12h), ordering, complete hourly coverage, units and finite bounded
values are checked. Every selected interval must have next_1_hours precipitation; no
6-hour amount is invented or divided into artificial hourly values.

The displayed interval is 24 hours beginning at the next whole UTC hour. Sum the 24
forward one-hour precipitation amounts; use the 25 instantaneous endpoints for temperature
and humidity ranges. UTC is converted to Asia/Dhaka in the UI. Retrieval time, provider
updated_at and forecast valid times are separate. Reports/phase7/live-weather.json contains
actual forecasts verified after acceptance; fixtures are separately labelled in tests.
Both verified locations returned available, zero-rain forecasts in the audit interval.
This is not a forecast-accuracy or farm-measurement validation.

## Honest coverage
Coverage is deliberately TWO districts: Dhaka and Rajshahi, represented by city reference
points, not district centroids or individual farms. No location is preselected. All 64
coordinates were not verified in this sprint; do not claim nationwide coverage.
- Dhaka: GeoNames 1185241, 23.71040 / 90.40744, truncated to four decimals.
  https://www.geonames.org/1185241/dhaka.html
- Rajshahi: GeoNames 1185128, 24.37400 / 88.60114, truncated to four decimals.
  https://www.geonames.org/1185128/rajshahi.html
GeoNames administrative hierarchy confirms the district associations. These records were
read on 2026-11-15. Their city scope is stated in the interface.

## Knowledge, applicability and AI
The existing four cards were audited. Rain adds drainage readiness and conditional wet-leaf
handling. Dry and unavailable conditions retrieve a new soil-moisture check; their reasons
differ. Neither dry forecasts nor wilting establish irrigation need. Reported standing water
always pins drainage first. Weather-only requests do not return every symptom card.
No temperature/humidity agronomic thresholds, disease-risk scores or pesticide advice exist.
Seasonal schedules were not added because transferring unreviewed regional timings would
be inappropriate.

The fifth card uses University of Minnesota Extension's tomato Watering section:
https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-tomatoes
Only consistent soil moisture/checking before irrigation is paraphrased. Minnesota planting
dates, water amounts and treatments are excluded. BAMIS rain drainage and Maryland wet-leaf
precautions remain source-linked. Exact short evidence, applicability conditions and checking
dates are in canonical knowledge records. Human Bangla/agronomic review is still pending.

The pinned FLAN-T5-small receives observations (possibly empty), district, compact verified
weather facts and each candidate's actual source passage. It scores only canonical actions;
raw generated text cannot reach farmers. The existing ten-second/single-outstanding-job
fallback is preserved. Safety priority is explicit, not inferred from language likelihood.

## Verification
- 79 Python tests pass: existing research/API safeguards plus provider-specific migrated
  fixtures, no-symptom district workflow, rain/dry/unavailable retrieval, source linkage,
  standing-water priority, persistent cache and failed-provider cooldown checks.
- Actual local-model comparison: 24/24 completed, 20/24 final orders unchanged from lookup,
  four differed; zero checked priority violations and valid source linkage throughout.
  No AI advantage is established. Relevance and worse agricultural ordering cannot be
  determined without expert labels. AI min/median/max: 0.093/0.288/3.906 seconds including
  initialization in the maximum. Fixture weather is not live weather.
- Desktop and mobile projects each exercise 360/390/440/768/1360 px, empty symptoms,
  both locations, labelled forecast fixtures and network recovery. Run each against a
  fresh server process to stay within the real ten-per-minute API limit. The initial
  combined run triggered HTTP 429 (12 passed, six failed); the limit was not weakened.
- Production build and Ruff pass. Mobile screenshots were visually inspected.
- Historical Phase 3–6 reports and Phase 3 manifests: 17 file hashes unchanged. No disease
  classifier or reserved-image inference was run. No checkpoints/datasets were changed.

## Startup
From /home/spidey/foshol-sathi, using the existing environment and model artifacts:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```
Open http://127.0.0.1:8000. Existing ignored .env supplies accepted MET configuration.
No deployment or purchase is required. Keep one worker. To demonstrate deterministic
fallback, restart with `rtk proxy env ADVISORY_AI_MODE=lookup .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log`.

Checks:
```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/verify_phase7.py
rtk proxy .venv/bin/ruff check services tests scripts/verify_phase7.py
cd apps/web
rtk proxy env EXPECT_AI=1 npm run test:e2e -- --project=desktop
# Restart API before the next project (rate guard stays enabled).
rtk proxy env EXPECT_AI=1 npm run test:e2e -- --project=mobile
```
Do not run scripts/verify_phase6.py: historical outputs are protected.

## One-minute demonstration
0–10s: select Dhaka; tomato is the sole crop. Leave optional observations closed.
10–25s: submit and show genuine MET Norway forecast, 24-hour interval, temperature,
humidity, retrieval time and model update time. Do not narrate rain when zero rain is shown.
25–40s: read the soil-moisture check and its conditional reason; open its source.
40–50s: repeat with Rajshahi, still without symptoms, showing actual location coverage.
50–60s: explain optional crop-health observations, pending human review and the unproven
AI advantage. For a standing-water example, open observations and select it; drainage
remains first even if the forecast is dry. Fixture rain must be labelled as test data.

May claim a working, climate-first local forecast-to-sourced-guidance application with
actual local text AI and honest fallback. Cannot claim validated climate prediction,
field-level measurements, disease detection, farmer outcomes, human review, all-district
coverage or model superiority. Manual actions left: agronomic review, farmer usability
study, organizer confirmation of challenge change. Live integration itself is verified.
No automatic commit, push, training, purchase or public deployment was performed.
