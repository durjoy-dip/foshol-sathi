# Feasibility evidence — 2026-11-14

Latest (2026-11-15): [real-image Phase 3 results](PHASE3_FIELD_RESULTS.md).
Both datasets were acquired. Neither model supports diagnostic release; the
decision is advisory-first Crop Guardian. This file's original Phase 1 findings
below are historical and must not be used in place of the measured field screen.

Phase 2 follow-up: [acquisition and field-validation status](PHASE2_FIELD_VALIDATION.md).
The Phase 1 synthetic checks below remain historical runtime evidence only.

## Decision

**GO for the feasibility tooling; NO-GO for diagnostic release pending field data.**
No Bangladesh field benchmark, disease accuracy, farmer test or yield impact has
been measured. The React/FastAPI application is gated on the field smoke test.
No training, deployment or dataset acquisition was performed in this milestone.

## Implemented

- CPU-only project and transitive dependency lock, explicit CPU wheel index.
- Two pinned standard-architecture model adapters; no remote Hub code or implicit
  inference-time download; safetensors loading and committed artifact hashes.
- Bounded explicit download with upstream checks, partial-file cleanup and local
  integrity receipt. Combined weights: **143,801,434 bytes**, below 160 MB ceiling.
- Strict provenance manifests, safe image decode, checksum/path validation,
  same-capture and exact/perceptual duplicate audit across reserved splits.
- Full original model labels/logits/scores; candidate-only research policies,
  separate calibration, and final-holdout opening marker. Calibration never grants
  release approval. Small/one-sided calibration sets produce no acceptance rules.
- Per-class and source-level metrics, denominators, Wilson intervals, accepted
  precision/coverage, abstention, false reassurance, unsupported acceptance,
  cold/first/warm timing and process-lifetime peak RSS.

## Observed checks

Both real checkpoints downloaded and passed size/hash verification. Standard
architecture state dictionaries loaded strictly on CPU. ResNet exposes 38
original labels; ConvNeXt exposes 13. No CUDA runtime is required.

Two repeated forwards on a **synthetic solid-colour 360×280 RGB fixture** were
deterministic for both models. Observed second forward time: approximately
**0.026 s ResNet**, **0.110 s ConvNeXt** on the development laptop with two Torch
threads. These are single synthetic runtime checks, not benchmark latency,
phone performance, field accuracy or a basis for model selection.

The calibration and smoke CLI paths ran end-to-end for both real checkpoints
using separate random synthetic images under /tmp. Each split contained one
fixture, so calibration enabled no rules and evaluation returned unknown. These
fixtures and reports are explicitly synthetic and are not part of the field set.
Process-lifetime peak RSS in that both-model CLI run was about 536 MB after ResNet
and 798 MB after ConvNeXt. These are combined-process observations, not isolated
model memory or a deployment capacity test.

Automated checks: **19 tests passed**. They cover model label ordering, ambiguous
mapping exclusion, default abstention, other-crop preservation, path/symlink
escape, checksum validation, split leakage/duplicates, image formats/dimensions,
EXIF normalization, calibration limits, policy binding, honest metric denominators,
missing artifacts, and downloader size/integrity boundaries. Missing evaluation
input was also checked: it exits nonzero with NOT RUN / INCOMPLETE.
The synthetic final-evaluation path completed for one selected model; a repeat
attempt was rejected by the existing holdout-opening marker. No real holdout was
opened by this check.

Lint and formatting are checked with Ruff. Models, environment, private results
and synthetic fixture images are ignored or outside the repository. No benchmark
output or performance score is substituted from model cards.

## Unrun checks and exact blockers

| Check | Status / blocker |
|---|---|
| 60-image Bangladesh smoke comparison | **NOT RUN**: no field images or reviewed manifests are present |
| Larger independent field holdout | **NOT RUN**: no reserved images, reviewed mappings/groups or frozen selected policy |
| Model-training independence | Unknown: incomplete upstream training-photo provenance |
| Annotation correctness | Unknown: field files and agronomic review unavailable |
| Dataset archive access/size | Planning landing pages loaded; file-list endpoints returned 403; archive download unverified |
| Calibrated disease probabilities | Not claimed; softmax is only a model score |
| ConvNeXt crop-screen pipeline | Not implemented; requires field evaluation before release |
| Blur/exposure/crop-quality rejection | Not evaluated; only format/size/dimension security checks exist |
| Hosting latency/concurrency | Not measured; no deployment performed |
| Bangla advice/farmer understanding | Not reviewed/tested; no UI in this milestone |

## Next gate

Acquire limited licensed images and complete SOURCE_REGISTER plus all three
manifests following data/manifests/README.md. Keep calibration, smoke/model
selection and final groups disjoint. Use the same 60 smoke inputs for both models.
Proceed only if the smoke run produces at least four correct accepted examples
of each target output and no clear unrelated-image disease output or unhealthy
healthy-appearance output. This remains a feasibility gate, not final accuracy.

Final proposed prototype targets: per-output accepted precision ≥90% with at
least 20 accepted outputs each; correct accepted recall ≥50% per supported class;
unhealthy→healthy ≤5%; challenge abstention ≥90%. Report denominators, intervals,
failure cases, domain limits and unknown pretraining overlap. Failure disables
diagnostic outputs. No tooling policy sets release_approved=true automatically.

Only after that evidence supports the scope should the web workflow be built.
Retain an advisory-first tomato/weather fallback without falsely claiming that
weather API plus deterministic rules establishes a new validated AI capability.
