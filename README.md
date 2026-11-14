# ফসলসাথী — Foshol Sathi

Team Odyssey's Bangladesh-focused tomato crop-health prototype. Current milestone:
**CPU feasibility harness**. No field accuracy has been measured or diagnostic
release enabled. The web application follows the feasibility gate.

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

Acquire licensed images using the [source register](docs/SOURCE_REGISTER.md) and
prepare the three [manifests](data/manifests/README.md). No dataset is downloaded
automatically. These commands require actual images and nonempty manifests:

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

The next milestone after data access and a passing smoke gate is React/TypeScript
with Vite served by FastAPI, transient secure uploads, evaluated abstention, and
reviewed Bangla advice. Weather is optional. This milestone includes no frontend,
server, deployment, database or runtime LLM.

See [observed evidence](docs/FEASIBILITY_REPORT.md) and the existing planning docs.
Exact portal cutoff and applicability of guide page 39 still need confirmation.

Phase 2 acquisition stopped after an official documentation request returned 403,
following the requested access policy. No field comparison was run. See the
[browser download handoff and exact next commands](docs/PHASE2_FIELD_VALIDATION.md),
[source-label review](docs/PHASE2_LABEL_AUDIT.md), and
[structured access log](reports/phase2_access.json). Diagnostic scope stays restricted.
