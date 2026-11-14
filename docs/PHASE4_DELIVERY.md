# Phase 4 delivery — first local farmer application

Date: 15 November 2026, Asia/Dhaka. Team Odyssey / ফসলসাথী.

## A–C. Working application

- Frontend: `apps/web`, React + TypeScript + Vite; self-hosted Noto Sans Bengali,
  Lucide icons and original SVG illustration. Mobile and desktop layouts, visible
  keyboard focus, labelled symptom controls, optional photo/camera input, preview,
  district/skip input, loading, cited results, uncertainty and recovery states.
- Backend: `services/api`, FastAPI. `Input` and `Result` schemas validate the core
  request and response; OpenAPI is exported to `docs/openapi.json`, with frontend
  response types generated into `apps/web/src/api-schema.d.ts`.
- One workflow: tomato → farmer-reported observations → optional supporting photo
  → retrieval of applicable precautions → local neural reranking when available
  → original source-backed Bangla cards → uncertainty and expert-referral steps.
- Photos are optional and **validated, never analyzed by a model** in this app.
  Both rejected disease classifiers and their research results remain preserved.
  The latest user scope supersedes Phase 3's earlier requirement to run the
  rejected ResNet on every upload. We do not run meaningless image inference to
  make an AI claim. Farmer observations are explicitly distinguished from vision.
- Tomato only. Nine approximate district contexts plus skip/not-listed; no precise
  location, accounts, payments, history, database, dashboard or agents.

## D. Genuine AI integration: verified local inference

The default `ADVISORY_AI_MODE=auto` uses **google/flan-t5-small**, Apache-2.0,
revision `0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab`, when verified local artifacts
are present. This is a text model, not a plant-disease model. Its purpose is narrow:
rank already-applicable, source-backed precaution cards using structured reported
observations. Candidate English glosses and observation translations are fixed in
code; displayed Bangla remains the curated knowledge text, never model prose.

The model scores each permitted action by conditional per-token loss, and orders
the retrieved cards. It does not update weights, generate a diagnosis, invent an
action, translate farmer free text or determine that a plant is healthy. All
retrieved cards remain available. This is auditable AI-assisted reranking, not
free-form agronomic reasoning or a validated improvement over simple lookup.

Verified checkpoint: **307,867,048 bytes**, plus about 2.4 MB tokenizer/configs;
total download capped at 315 MB. Pinned artifact IDs/hashes and licence are in
`content/advisory-model.lock.json`. We reused installed CPU Torch/Transformers;
no model training or new ML runtime package was needed. Downloads are explicit;
the API never downloads a model. Files remain ignored under models/checkpoints/.
Standard T5 code and safetensors only; inference is offline and no image is sent.

**Actual inference evidence:** `reports/phase4/local-ai-verification.json` records
three structured cases (spots; standing water; yellowing + wilting), returned card
IDs/source IDs and measured timings. The first call including loading took about
3.25 s; the two later calls took about 0.04 s and 0.24 s. These three observations
are execution checks, not an agronomic quality benchmark or a latency guarantee.
Two automated API tests also execute the real local model, and browser tests
verified the real AI mode on desktop/mobile. No API key or paid call is involved.

An initial restricted-runtime attempt stalled and was interrupted. A normal-host
forward pass, the recorded scenarios and actual API/browser checks then succeeded.
Transformers emits a tied-weight metadata warning for this upstream checkpoint;
it retains the distinct checkpoint tensors. We did not change weights/config to
silence it. Runtime-specific restrictions and model loading overhead remain risks.

**Functional non-AI fallback:** missing artifacts, explicit lookup mode, or AI
failure uses deterministic symptom/tag retrieval. API returns
`ai.mode=source_lookup`, `ai.method=none` and an explicit reason/message. It never
claims inference happened. Real local completion returns `ai.mode=ai_selection`,
`ai.method=local_reranking`, pinned model identity and `reason=completed`.
Internal reranking scores never appear in the farmer response.

**Optional Ollama alternative:** configure an existing localhost model via
OLLAMA_MODEL. Only selected IDs from retrieved cards can be returned, with strict
schema, completion/model checks, a 64 KB response cap and a 20-second deadline.
Malformed/unsupported/free-text outputs trigger visible lookup fallback. The
provider never receives photos. Ollama protocol tests use clearly labelled mocks;
its live endpoint returned connection refused, so **live Ollama is unverified**.
The working AI path is the local pinned T5 model, not the mocked Ollama endpoint.

## E. Agricultural content and citations

`content/knowledge.json` is a small versioned, auditable knowledge table. Sources
were re-read on 15 November 2026:

- [University of Maryland Extension: Bacterial Diseases of Tomato](https://extension.umd.edu/resource/bacterial-diseases-tomato)
  — only general cultural precautions about wet foliage, overhead watering and
  avoiding crowding were paraphrased. A disease-specific source is not evidence
  that the farmer has that disease.
- [DAE/BAMIS: টমাটো](https://www.bamis.gov.bd/crops/view/13)
  — only waterlogging/channel irrigation precautions were used. Other page
  inconsistencies and pesticide instructions were excluded.

Every advice card has stable source IDs; every returned source has an exact URL,
title, passage locator and checking date. No whole article or source photograph
was copied. Expert escalation/retake instructions are product safeguards, not
claimed disease-specific prescriptions. The model cannot create a new citation.
**Bangla and agronomic human review is still pending**, stated in the interface.
No pesticide, dose, definitive disease assertion, healthy guarantee or loss-saving
claim is supplied. Translation/source checking by a coding assistant does not
equal expert or farmer validation.

## F. Weather status

The optional server-side Open-Meteo adapter is implemented with coarse district
coordinates, next-24-hour precipitation, timestamps, units/freshness checks,
two-second network timeout and 30-minute in-memory cache. Forecast failures never
block advice. Rain may add only a sourced drainage precaution; it does not predict
disease. Response distinguishes disabled/no_location/unavailable/available.

Weather is **disabled by default**. Both WEATHER_ENABLED=true and
WEATHER_TERMS_CONFIRMED=true are required. No live forecast was requested or
presented as verified during delivery. Mocked tests cover availability, malformed/
stale data and outages. For usage conditions see
[Open-Meteo terms](https://open-meteo.com/en/terms): the free endpoint is restricted
to non-commercial use, including limits/attribution; promotional/commercial use
may need a subscription. No subscription was purchased. Confirm applicability
before enabling, then perform and record a real forecast smoke check.

## G–H. Validation, safety and remaining limits

Baseline: 29 research tests passed before changes. Application tests cover
request validation, grounded citation subsets, no disease-classifier calls,
optional photo behavior, magic-format/decode/dimension checks, animated files,
file/request limits including chunked requests, cleanup, CORS, rate limits,
visible fallback, invalid AI output, optional weather and actual local AI.
Final counts and verification are recorded in reports/phase4/verification.json.

Six Playwright checks pass in explicit lookup mode and six in actual AI mode,
covering desktop (1360 px), mobile (390 px), upload, preview, citations, live result,
missing observations, failed connections and no horizontal overflow. These are
Chrome viewport tests, not real rural-device or farmer usability studies. Frontend
TypeScript/build, Python lint/format, OpenAPI/type generation and whitespace checks
pass. Fonts are local; frontend/font redistribution licences ship in public/licenses.

Upload limits remain **5 MiB/image, 6 MiB/request, 12 MP, 256-pixel minimum short
edge**, JPEG/PNG/single-frame WebP. Never trust filename/browser MIME. Multipart
streams are capped before unbounded parsing, file counts are limited, decoded
images use the existing guard, and temporary/spooled files are closed. No photo
is saved to application storage, logged, sent to the advisory model or used for
training. No arbitrary image URL/path is accepted. Rate limiting uses transient
in-memory client IP timestamps; no analytics/database is added.

One server worker, at most two active advice requests, serial access to the local
text model and two Torch threads. Optional Ollama is restricted to a configured
loopback HTTP origin; no browser secrets. CORS is explicit; no credentialed wildcard.
API failures have Bangla messages; service failure is not an inference result.
Health/readiness indicate knowledge/fallback service readiness; ai_configured is
configuration/artifact presence, not a fresh model health test.

No diagnostic release is approved. Source/district selection, AI reranking quality,
Bangla comprehension, real-device connectivity and farmer impact need further
review. General OOD/image understanding remains absent. Phase 3's negative results
were neither replaced nor reinterpreted. Protected report/manifests/checkpoint-lock
hashes and original archive hashes are checked at handoff; final-holdout inference
is never run.

## I. Exact Ubuntu commands

From `/home/spidey/foshol-sathi`, using Python 3.12, Node 22 and uv:

```bash
rtk proxy uv sync --frozen --extra dev
rtk proxy npm --prefix apps/web ci
# Optional on a fresh checkout; already present and verified in this workspace:
rtk proxy .venv/bin/python -m services.api.local_model
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log --limit-concurrency 16
```

Open **http://127.0.0.1:8000**. OpenAPI docs: **http://127.0.0.1:8000/docs**.
The app works without the optional text model using its visibly labelled fallback.
No internet is needed at runtime for the local AI/knowledge path. Source links
require connectivity when opened. Do not use --reload or multiple workers for a
recorded model-memory/latency demonstration.

Explicit non-AI fallback, with the normal server stopped:

```bash
rtk proxy env ADVISORY_AI_MODE=lookup .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Development: run the backend above, then in a second terminal:

```bash
rtk proxy npm --prefix apps/web run dev
```

Open http://127.0.0.1:5173. Vite proxies API calls to localhost:8000.
`.env.example` documents settings; the app reads process environment, **not .env
automatically**. Export only the settings needed or use the explicit env command.

Checks (browser tests require installed Google Chrome and a running local app):

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check ml services tests
rtk proxy npm --prefix apps/web run build
# Run against the default local-AI server, from apps/web:
rtk proxy env EXPECT_AI=1 npm run test:e2e
# Against the explicit lookup server instead:
rtk proxy npm run test:e2e
```

To regenerate API types after schema changes:

```bash
rtk proxy .venv/bin/python scripts/export_openapi.py
rtk proxy npm --prefix apps/web run types:api
```

In restricted Codex sandboxes, async API/local-model/browser verification may
require the approved normal-host execution path; the test stalls are not passing
test results. Ordinary Ubuntu execution was verified successfully.

## J. One-minute reproducible demo

1. **0–10 s:** show the Bangla landing page. State that this is a symptom-guided
   advisory prototype; current image classifiers were rejected after field tests.
2. **10–25 s:** choose পাতায় দাগ and optionally পিরোজপুর. Add a permitted photo if
   desired; read the visible “validated, not analyzed” distinction. Submit.
3. **25–40 s:** show the actual local-AI badge/message, ordered precautions and
   their source links. Explain that the AI ranks retrieved advice, not diagnoses.
4. **40–50 s:** open a source and the limitations. Show expert-referral steps and
   the absence of a disease/confidence/healthy conclusion.
5. **50–60 s:** explain that missing AI falls back explicitly to source lookup,
   and that farmer comprehension/agronomic outcomes have not been measured.

For a fallback recording, restart with lookup mode and repeat; do not mock or
label a recording as live. The official 180-second submission still uses
0–30 problem, 30–60 solution, 60–120 actual demo, 120–150 AI approach, 150–180
impact/next steps. Present Phase 3 failures and unmeasured impact honestly.

## K. Manual actions and competition alignment

Local operation needs no account, API key or purchase. For a fresh checkout,
install prerequisites, install locked dependencies, optionally fetch the pinned
text checkpoint, build and launch using the commands above.

Before claiming broader readiness:

- Have a Bangla-speaking agronomist review the four precaution cards and farmers
  check comprehension. Do not convert pending review into an achieved outcome.
- Confirm Open-Meteo terms for this competition/product use before enabling it;
  then verify a real district forecast. Live weather remains unverified now.
- If using Ollama instead of the verified local model, provide an already running
  localhost service/model and verify actual responses. No install/pull is automatic.
- Confirm portal cutoff/time and whether the registration challenge may change.

**Crop Guardian explicitly expects image-based disease/pest detection. This app
does not demonstrate credible image understanding and must not be pitched as
meeting that capability.** Recommend discussing a primary-challenge switch to
**Climate Smart Farming** with the organizers: sourced, AI-ranked advisory is a
better fit, provided permitted real weather is enabled and demonstrated. Until
that integration is verified, do not claim the full climate capability either.
Changing the registered challenge is a team/organizer action, not something this
implementation has done. The guide's stronger page-39 RAG/graph wording also
still needs clarification; adding unrelated infrastructure would not solve it.

No public deployment, paid purchase, automatic commit or push was performed.
