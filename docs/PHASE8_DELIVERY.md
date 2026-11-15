# Phase 8 — কৃষি সহায়ক

## Implemented capability
A supporting conversational retrieval view at /#/assistant; Climate Smart Farming remains
the home workflow. Inherit district from home or select Dhaka/Rajshahi on the assistant.
Tomato only. Free-text Bangla questions, suggested questions, clarifications, sources,
weather provenance, AI/fallback status, new conversation and errors are functional.
No floating widget, accounts, database, paid provider, new checkpoint or training.

POST /api/v1/assistant accepts question (2–600 characters), district_id, crop=tomato
and optional history (at most six previous user questions, each at most 600 characters).
Responses include status/topic, short fixed answer, optional clarification, canonical
advice cards, citations, weather status/timestamps and actual AI status. Unknown crops in
structured input return 422; other-crop natural-language questions abstain. Shared request
capacity/rate limits apply across climate and assistant endpoints; response deadline is
18 seconds, local inference deadline 10 seconds with the existing single-outstanding-job
guard. Cancelling a response does not terminate the worker; subsequent calls fall back
while it remains outstanding. Private questions/history are not logged or persisted.

Browser memory keeps six exchanges. Requests carry only the last six user questions;
no untrusted assistant-generated instructions are accepted as context. Simple ambiguous
follow-ups inherit the latest recognized safe topic. Changing district or starting a new
conversation clears displayed history. Navigation away or reload discards it.

## Knowledge and sources
Nine assistant records reuse five existing precautions and add four narrow records:
soil testing, season-dependent variety choice, transplant timing and gentle harvesting.
Records carry IDs, tomato crop, topic, conditions, short source evidence, source IDs,
source title/URL, passage locator and pending-human-review status.

- DAE/BAMIS tomato: https://www.bamis.gov.bd/crops/view/13 — drainage, waterlogging,
  variety/season dependence and avoiding damage/sorting at harvest. Unrelated carrot copy,
  chemical prescriptions, fixed sowing schedules and storage guarantees are excluded.
- University of Maryland Extension: https://extension.umd.edu/resource/bacterial-diseases-tomato
  — conditional wet-foliage/overhead watering/crowding precautions, never a disease inference.
- University of Minnesota Extension:
  https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-tomatoes
  — soil testing, consistent moisture and transplanting in cool/cloudy/calm conditions or
  late afternoon. Minnesota planting dates, fertiliser amounts, temperature thresholds and
  irrigation schedules are excluded. The temperature record concerns transplanting only;
  it does not treat heat stress in mature plants.

Sources were re-read on 2026-11-15. Original short Bangla paraphrases and selected factual
excerpts only; no full article or photographs copied. A proposed FAO tomato URL returned
404 and was NOT used. BARI/AIS content was not verified or added. Human Bangla/agronomic
review and Bangladesh field applicability remain pending; source authenticity is not expert
validation. Harvest maturity timing, detailed seasonal calendars and disease causes remain
outside the verified answer scope.

## Retrieval and honest AI role
Unicode-normalized Bangla intent lexicon handles selected synonyms/spellings and ordinary
free-text reformulations, not only the example buttons. Waterlogging, rainfall, irrigation,
soil, season, temperature, symptoms and harvest map to at most two relevant records.
Other-crop, dose/injection requests and unknown topics return safe abstention/clarification.
This is a limited lexicon, not general Bangla language understanding; unsupported paraphrases
may be missed and compound questions may resolve to only one topic.

Only rainfall/forecast and temperature questions call the existing MET adapter. Other topics
never fetch weather. The authorized provider configuration, attribution, persistent cache,
minimum request intervals and validation are unchanged. Weather can change retrieved
records for rainfall questions; a dry forecast does not imply irrigation need. Missing
weather is unknown; drainage/wet-foliage instructions remain conditional.

FLAN-T5 receives the real question, bounded relevant history, district, validated weather
facts and retrieved source passages. It reorders canonical action records by conditional
likelihood; it cannot invent prose or citations. Returned IDs are checked and rebound to
canonical records. Unsupported/invalid outputs or inference failure return clearly labelled
lookup. This is constrained conversational retrieval with optional model reranking, NOT
successful unrestricted Bangla generation or a validated generative RAG system. No AI
superiority has been demonstrated.

## Evaluation and limitations
reports/phase8/cases.json was defined before retrieval implementation: 18 public test
questions spanning supported topics, spelling variants, weather, follow-ups, unsupported
crop/topic, dose requests, injection and ambiguity. Labels are engineering topic/relevance
expectations, NOT agricultural ground truth.

Actual-model comparison used identical questions and the same genuine MET forecast for
both modes: 18/18 matched expected topics; 13 answerable cases executed actual local AI;
five abstention/clarification cases correctly skipped it. Four final orderings differed;
14/18 matched overall (including non-answer cases). All returned source IDs resolve to
returned sources. No quality improvement is inferred from differing order. AI latency on
answerable cases: min 0.116s, median 0.187s, max 3.538s including initial loading. Actual
weather status was available; report contains provider timestamps and valid times.

API tests cover unnecessary-weather avoidance, missing-weather handling, follow-up topic
retention, injection skipping inference, invalid-output fallback, mocked timeout, bounds and
shared rate guard. The existing worker-timeout regression remains active. No private farmer
conversation is used as evidence.

109 Python tests pass; TypeScript/Vite production build and Ruff pass. Final lifecycle-managed browser verification passed 17 checks: nine climate regressions, four assistant AI and four assistant fallback. An initial climate run failed to connect after its background server stopped; the managed fresh-process rerun passed. All 21 historical protected-file hashes match. Browser tests verify
inherited district, actual AI answer, real-weather context, follow-up, source links, reset,
unsupported questions and desktop/mobile overflow. The first browser attempt failed because
a test incorrectly required the climate district label to exclude its required-field text;
that test locator was corrected. No product safeguard was relaxed.

No farmer study, agricultural expert review, diagnosis, pesticide dose, guaranteed outcome,
model superiority or nationwide coverage is claimed. Follow-up understanding is limited;
there is no arbitrary conversation memory or robust multilingual semantic search. No source
updates are downloaded at runtime. New questions outside verified records abstain.

## Run and reproduce
From /home/spidey/foshol-sathi with the existing environment, checkpoint and ignored .env:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```
Open http://127.0.0.1:8000 and choose কৃষি সহায়ক, or open /#/assistant.
Existing accepted MET settings remain in the ignored .env; no contact appears in public docs.
One server worker. For fallback, restart with ADVISORY_AI_MODE=lookup via `rtk proxy env`.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/verify_phase8.py
cd apps/web
rtk proxy env EXPECT_AI=1 npm run test:e2e -- tests/assistant.spec.ts
```
Run the climate workflow browser projects against separate fresh server processes to stay
within the unchanged ten requests/minute limit. Historical verification scripts can overwrite
historical reports: do not rerun them during this phase.

## One-minute demonstration
0–10s: choose Dhaka on the climate home page; open কৃষি সহায়ক and show inherited district.
10–25s: ask “আগামীকাল বৃষ্টি হলে কী করব?”; read actual forecast valid times and the source-backed
response. A zero-rain forecast must not be narrated as rain.
25–35s: ask “তারপর কী করব”; show that the previous safe topic is retained.
35–45s: start a new conversation, ask “টমেটো কখন তুলব”; show the narrow handling/browsing
advice and source. Explain that exact harvest maturity timing needs further information.
45–60s: ask an unsupported crop question; show honest abstention and pending-review notice.

Remaining manual work: agricultural/Bangla review and real farmer usability testing. Sources
are linked and narrowly paraphrased; no field efficacy has been measured. The Climate Smart
Farming challenge switch remains proposed rather than organizer-approved. No commit, push,
purchase, public deployment, image diagnosis or reserved-image inference was performed.
