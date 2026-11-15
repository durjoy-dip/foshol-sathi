# Phase 8: কৃষি সহায়ক

[Assistant delivery, limits, verification and demo](docs/PHASE8_DELIVERY.md). The climate-first home workflow remains primary; open /#/assistant for source-grounded Bangla questions.

# Phase 7: climate-first MVP

[Current delivery, live configuration and run instructions](docs/PHASE7_DELIVERY.md). Two verified district reference points; symptoms optional. MET Norway replaces the former disabled provider.

# Phase 6: weather-aware advisory

See [current delivery and run instructions](docs/PHASE6_DELIVERY.md). Climate Smart Farming is proposed, not organizer-approved. Live weather remains disabled pending intended-use permission.

# ফসলসাথী — Foshol Sathi

## Run the working advisory app

Phase 4 now provides a Bangla-first React/TypeScript frontend and FastAPI service,
with a verified local text-AI path and an explicitly labelled non-AI fallback.
Photos are optional and validated only; **no disease classifier is approved**.
The AI orders retrieved source-backed precautions from farmer-reported symptoms.

```bash
rtk proxy uv sync --frozen --extra dev
rtk proxy npm --prefix apps/web ci
# Optional on fresh checkouts; already verified in this workspace:
rtk proxy .venv/bin/python -m services.api.local_model
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open **http://127.0.0.1:8000**. Without local text-model artifacts it still runs in
source-lookup mode. Weather is implemented but disabled pending terms confirmation.
No API key, account, crop-model execution or database is required.

[Full A–K delivery, testing, AI status, limitations and one-minute demo](docs/PHASE4_DELIVERY.md).
[Actual local-AI verification](reports/phase4/local-ai-verification.json).
The following sections preserve the research/evaluation workflow and its failures.

## Research harness and preserved evidence

Team Odyssey's Bangladesh-focused tomato crop-health prototype. Current milestone:
**Actual-image feasibility screen completed**. Two manually acquired datasets
were audited and both models evaluated on the same 60 real images. Neither
supports diagnostic release. The next milestone is a Bangla advisory-first photo
workflow with real inference and explicit abstention.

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

The disease-detection smoke gate failed. The next milestone is React/TypeScript
with Vite served by FastAPI, transient secure uploads, actual ML execution with
an empty diagnostic release allowlist, and reviewed Bangla advice. Weather is
optional. No frontend/server/deployment has been built in the current data phase.

See [observed evidence](docs/FEASIBILITY_REPORT.md) and the existing planning docs.
Exact portal cutoff and applicability of guide page 39 still need confirmation.

Historically, Phase 2 acquisition stopped after an official documentation request returned 403,
following the requested access policy. No field comparison was run. See the
[browser download handoff and exact next commands](docs/PHASE2_FIELD_VALIDATION.md),
[source-label review](docs/PHASE2_LABEL_AUDIT.md), and
[structured access log](reports/phase2_access.json). Phase 3 supersedes that data
access blocker with actual local evaluation; diagnostic release remains disabled.
