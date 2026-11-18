# ফসলসাথী — Foshol Sathi

The public advisory API accepts crop, district, growth stage and observations as
form fields. File and photo uploads are disabled. Disease-reference images remain
available for reading, and the research image tools run offline.

Phase 9.1E adds independent feature selections, intentional crop choice,
animated mobile menu feedback, clearer forecast periods and assistant reading
behavior. [Delivery and verification](docs/PHASE91E_DELIVERY.md).

Phase 9.1C separates the photographic homepage from the dedicated weather
workflow at `/#/weather`, refines navigation and adds contextual crop-health
questions and calendar-only district filtering. Legacy `/#care` remains supported.
[Delivery, previews and manual checks](docs/PHASE91C_DELIVERY.md).

Phase 9.1B adds district-free crop-health precautions, verified partial regional
calendars and **nine educational disease photographs** across tomato, Aman rice
and potato. [Coverage, sources, licences and manual checks](docs/PHASE91B_DELIVERY.md).
Calendar coverage is crop-specific: tomato 12 districts, Aman 12, potato 7;
unsupported regions have no Dhaka fallback. Image classification remains disabled.

Phase 9.1A corrects fixed navigation, shared district search, retained advisory
results and weather failure handling. [Delivery and manual checks](docs/PHASE91A_DELIVERY.md).
[64-district weather audit](reports/phase91a/DISTRICT_WEATHER.md): 41 available,
23 unavailable in the recorded run; nationwide live reliability is not claimed.

Phase 9.1 adds an editorial, climate-first homepage with licensed Bangladesh
photography and shared navigation across all four features. Backend workflows and
research evidence are preserved. [Delivery and manual verification](docs/PHASE91_DELIVERY.md)
and [new browser evidence](reports/phase91/browser.json).

Phase 8.6 completed a bounded tomato transfer-learning experiment. **The deployment
gate failed; image assistance remains disabled.** The climate-first app is unchanged.
[Measured results, methodology and manual checks](docs/PHASE86_DELIVERY.md).

Phase 8.5 implements a climate-first Bangla application for **tomato, Aman rice
and potato**, with shared crop/stage/district context, source-backed precautions,
কৃষি সহায়ক, optional ফসলের স্বাস্থ্য and regional ফসলের ক্যালেন্ডার.
Climate Smart Farming is the proposed primary challenge, not organizer-approved.

[Current delivery, verified coverage, limitations and demo](docs/PHASE85_DELIVERY.md).
[New verification evidence](reports/phase85/verification.json).
Historical Phase 3–8 evidence is preserved.

## Run locally

See the [container build and Azure deployment runbook](deploy/README.md) for
the production image and Consumption configuration.

Use the existing Python environment, frontend dependencies and pinned local text
checkpoint. The existing ignored `.env` contains accepted MET settings; do not
publish it. Fresh installations must accept provider terms and configure their
own legitimate contact as described in `.env.example`.

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m services.api.serve
```

Open **http://127.0.0.1:8765**. Keep one server worker. Port 8765 avoids the older
application instance found on 8000 during verification. No database, paid API or
public deployment is needed. Missing local text artifacts produce labelled
source lookup; no model download occurs automatically.

Build the frontend before starting the API. Ship the entire `apps/web/dist`
directory, including `.vite/manifest.json`, `assets/` and `licenses/`. Use
`/healthz` for process liveness and `/readyz` for readiness. Readiness requires
the advisory knowledge, the frontend entry page, its referenced build assets and
the photography acknowledgements. Smoke-test the Bangla homepage and its assets
through the serving process.

The documented server binds to loopback on port 8765. Set `BIND_HOST` and
`PORT` in the service environment if your host requires another listener.
It ignores forwarding headers by default. Behind a reverse proxy, set
`TRUSTED_PROXY_IPS` in the service environment to the exact, comma-separated
IP addresses of your controlled proxy peers. Configure the ingress to replace
incoming forwarding headers with the client address it observed and restrict
origin access to those proxies. The launcher rejects wildcards and CIDRs.
The assistant and weather analysis share 10 requests per client IP per rolling
60 seconds and two concurrent request slots on one worker. A 429 includes
`Retry-After`. Users behind the same NAT can share a quota. Check header
replacement, client isolation, retry and readiness through the actual ingress.

The assistant accepts the suggested questions and bounded Bangla question forms.
A full question must identify a supported intent for the selected crop. Unknown
qualifiers, conflicting crops and uncertain observations prompt a guided retry.
Only an affirmative current observation can select dry/wet irrigation advice.
For weather, the choices are the general outlook and tomorrow in Bangladesh.
An ISO date, unambiguous day/month/year, or Bangla day–month name–year for tomorrow
selects that day's forecast. Other dates, sub-day windows and mixed periods
require clarification. Send the returned structured context for a dated
follow-up. Plain question history cannot establish a calendar date. When the
weather service is unavailable, the app can offer source-based precautions.

The local registry contains 64 district reference points; actual MET checks were
performed for Dhaka, Rajshahi and Sylhet. Forecasts cover up to three defined
periods; partial coverage is labelled. Coordinates are approximate and community
provenance is documented. Calendars retain **Dhaka regional applicability** and
are not farm-specific schedules. Aman guidance is not Aus/Boro guidance.

AI reranks canonical precautions; it does not generate unrestricted advice.
No AI advantage over deterministic lookup was demonstrated. Agricultural/Bangla
human review and farmer usability testing remain pending. There is no image
analysis or confirmed disease diagnosis in the farmer workflow.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/python scripts/verify_phase85.py
# Stop your own server on 8765 first; starts/stops isolated test processes:
rtk proxy .venv/bin/python scripts/verify_phase85_browser.py
```

Verification scripts write **only new Phase 8.5 reports**. Do not rerun older
verification scripts: they overwrite historical evidence. The research commands
below are documentation, not instructions to open the reserved evaluation set.

## Research harness and preserved evidence

Team Odyssey's Bangladesh-focused tomato crop-health prototype. Current milestone:
**Actual-image feasibility screen completed**. Two manually acquired datasets
were audited and both models evaluated on the same 60 real images. Neither
supports diagnostic release. The current web application is climate-first, with source-grounded advisory and
explicit abstention; image diagnosis remains unavailable.

See [Phase 3 results](docs/PHASE3_FIELD_RESULTS.md),
[machine-readable evidence](reports/phase3/summary.json), and the
[next API/implementation contract](docs/PHASE3_API_CONTRACT.md).

## Setup

Ubuntu, Python 3.12, and uv are required. `uv.lock` pins dependencies; PyTorch and
torchvision use the explicit CPU wheel index. No CUDA packages or training.

```bash
rtk proxy uv sync --frozen --extra dev
rtk proxy .venv/bin/python -m ml.fetch_models
rtk proxy .venv/bin/python -m pytest
```

Allow roughly 2 GB for environment/cache plus 144 MB of checkpoints and your
selected images. Downloading is explicit; inference is offline. No Hub code runs.
The downloader fetches only pinned configs and weights, verifies hashes, and
enforces a 160,000,000-byte combined weight ceiling.

## Evaluation

For generic harness usage, acquire licensed images using the [source register](docs/SOURCE_REGISTER.md) and
prepare the three [manifests](data/manifests/README.md). No dataset is downloaded
automatically. Actual Phase 3 commands use frozen manifests under
`data/manifests/phase3/` and separate policy/output directories; see
[executed commands](reports/phase3/commands.txt). The following generic template
requires actual images and nonempty manifests:

```bash
rtk proxy .venv/bin/python -m ml.audit_data --data-root data/raw \
  --manifest data/manifests/calibration.jsonl \
  --manifest data/manifests/smoke.jsonl --manifest data/manifests/final.jsonl

rtk proxy .venv/bin/python -m ml.evaluate --mode calibrate --models both \
  --data-root data/raw --manifest data/manifests/calibration.jsonl \
  --all-manifests data/manifests/calibration.jsonl data/manifests/smoke.jsonl data/manifests/final.jsonl

rtk proxy .venv/bin/python -m ml.evaluate --mode evaluate --models both \
  --data-root data/raw --manifest data/manifests/smoke.jsonl \
  --all-manifests data/manifests/calibration.jsonl data/manifests/smoke.jsonl data/manifests/final.jsonl
```

Select one model and freeze its policy before opening the final manifest. Use
`--mode evaluate --models resnet` (or convnext) and set `--manifest` to final.jsonl.
A marker prevents silently reopening final results; failures consume that opening
too. Preserve the evidence and describe later repeats honestly. Never tune on it.

Private per-image results default to data/private/results and policies to
data/private/policies. Calibration creates research policies only. No automatic
release approval is possible. Missing policy means unknown; missing images or
artifacts mean NOT RUN / INCOMPLETE. ConvNeXt crop screening and evaluated image
quality checks remain prerequisites for release, beyond basic format/dimensions.

Reports preserve full original labels/logits/scores, confusion matrices, class
metrics, accepted precision/coverage, abstention, false reassurance and timing.
Scores are not disease probabilities. First inference is separated from warm
latency; RSS is the Linux process-lifetime peak, including earlier models in a
both-model run. Use separate model processes for isolated memory comparison.

The disease-detection smoke gate failed. The React/TypeScript and FastAPI
application now runs locally with MET forecasts and constrained text reranking.
These research results remain unchanged; no diagnostic release is approved.

See [observed evidence](docs/FEASIBILITY_REPORT.md) and the existing planning docs.
Exact portal cutoff and applicability of guide page 39 still need confirmation.

Historically, Phase 2 acquisition stopped after an official documentation request returned 403,
following the requested access policy. No field comparison was run. See the
[browser download handoff and exact next commands](docs/PHASE2_FIELD_VALIDATION.md),
[source-label review](docs/PHASE2_LABEL_AUDIT.md), and
[structured access log](reports/phase2_access.json). Phase 3 supersedes that data
access blocker with actual local evaluation; diagnostic release remains disabled.
### Phase 9.1D

Compact mobile navigation, refreshed licensed homepage photography, centralized
credits, submitted-district emphasis, shared feature icons, exact route titles
and Bengali copy refinements are documented in
[the Phase 9.1D delivery report](docs/PHASE91D_DELIVERY.md).
