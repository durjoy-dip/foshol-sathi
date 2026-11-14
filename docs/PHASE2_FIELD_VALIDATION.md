# Phase 2 — acquisition stopped; field comparison not run

Date: **2026-11-14, Asia/Dhaka**.

## Decision: RESTRICT

Keep all diagnostic release outputs disabled pending real field evidence.
This is an operational restriction caused by unavailable files, not a finding
that any disease performs well or badly. Access failure cannot justify a claim
of poor model reliability or a reliability-driven pivot. No model is selected.

## What was done

Inspected the feasibility report, README, manifests guide, source register,
adapters, evaluation CLI, mapping, metrics, policy, ignore rules and tests. The
working tree was clean. **All 19 existing tests passed before any changes.**
No inference/adaptor/policy code or dependency was changed. The tests are tooling
checks; no synthetic images were used as Phase 2 field evidence.
After the documentation updates, all **19 tests passed again**. `git diff --check`
passed; the structured access JSON parsed successfully and all referenced original
model label strings were checked against the pinned model lock.

Rechecked the three official dataset landing pages. Titles, version-1 DOIs,
attributions, CC BY 4.0 declarations and publisher counts are in SOURCE_REGISTER.
Actual filenames, archive sizes, file hashes and image/annotation contents remain
unknown. No dataset/archive/image download was initiated.

The official documentation's indexed content confirms the current API host and
read metadata endpoints. The direct documentation GET returned **HTTP 403** after
a sandbox DNS failure and one permitted retry outside the sandbox. Automated
Mendeley requests stopped immediately. Current-host dataset endpoints were not
tested, so their availability must not be reported as a measured 403 result.
Request evidence: `reports/phase2_access.json`.

## Browser-download handoff

The exact remote filenames cannot be identified from the retrieved pages: the
Files sections were empty in the retrieved HTML. **Do not guess archive names.**
These are the precise dataset/version records to open in a normal browser:

1. **Required A:** https://data.mendeley.com/datasets/jttrv2w27r/1 —
   “Tomato Leaf Disease Classification Dataset”, DOI `10.17632/jttrv2w27r.1`.
2. **Required B:** https://data.mendeley.com/datasets/74zvtzx9pr/1 —
   “A High-Resolution Image Dataset of Tomato (Solanum lycopersicum) Leaves for
   Multi-Class Disease Detection and Classification from Bangladesh”, DOI
   `10.17632/74zvtzx9pr.1`.
3. **Optional C, defer initially:** https://data.mendeley.com/datasets/rnbsw72zb5/1 —
   “Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment”,
   DOI `10.17632/rnbsw72zb5.1`.

For A and B, in order:

- Check title, version 1 and CC BY 4.0. Let the Files section finish loading;
  use normal site sign-in only if requested. Do not change hosts or bypass blocks.
- Before downloading, record every listed filename, size, file ID if shown and
  any README/annotation description. Use the official citation/export control if
  offered; otherwise retain the displayed authors/title/DOI/licence manually.
- Prefer individual originals plus their README/annotation files if the interface
  exposes them. A needs Bacterial Spot, Healthy and separate Early/Late Blight
  originals for the planned calibration/smoke, plus documented unsupported controls.
  B needs Disease-Free and Bacterial Spot plus documented challenging conditions.
  Do not choose visually easy examples based on predictions.
- If only an archive is exposed, record its **exact filename and displayed size**
  and obtain approval for that transfer before downloading a large archive. Do
  not click Download All on an unknown-size collection. If the site exposes no
  size, report that uncertainty first. There is no verified size estimate here.
- After approval if needed, use that official file's download control. Save the
  original under `data/raw/<dataset-id>/v1/`, retaining its server filename. Store
  file-list/citation evidence there too. Those directories are already ignored.
- Preserve original bytes and annotations. Do not extract over an existing
  acquisition, rename class folders, merge datasets, flatten capture structure,
  or derive labels yet. Archive contents need traversal/symlink and expanded-size
  inspection before extraction; high-resolution images may exceed decode limits.
- Record actual download date, declared/actual size, checksums and local
  acquisition group. If the browser is also blocked, stop and report the visible
  error; no alternate mirror is approved by this phase.

For optional C, the relevant originals are both its published training and
validation image collections **and corresponding region-annotation text files**,
preserving their supplied split. The remote filenames remain unverified; it is
not necessary to download C to unblock the initial A/B comparison.

The next user-provided information needed is A/B's file listing with filenames
and sizes, or the local paths of already acquired official files. No large
transfer has been approved or performed by the agent.

## Manifest contract and next commands

Each JSONL row requires exactly these nonempty string fields:

```text
sample_id, relative_path, source_id, source_version, source_label,
evaluation_label, group_id, split, sha256, licence_url
```

Use paths relative to explicit `--data-root`. Preserve source labels verbatim;
aliases must pass the existing mapping. Splits are calibration/smoke/final.
Map only reviewed candidate labels; unsupported/ambiguous images use unknown,
and binary diseased annotations use unhealthy. C's H requires reviewed conversion
before it can be a specific healthy_appearance evaluation label.

The current decoder enforces JPEG/PNG/single-frame WebP, ≤5 MiB, ≤12 megapixels
and minimum short edge 256. Inventory originals before deciding exclusions.
Do not silently discard high-resolution or corrupt files. Document each failure;
any future normalized derivative must retain original hash/acquisition/capture
lineage and stay in the same split. Do not loosen upload safeguards to fit data.

After actual inventory, grouping and human label review, freeze calibration,
60-image smoke and reserved final manifests following data/manifests/README.md.
No reviewed manifests are created now because zero real images are available.

Commands below match the existing CLI and have **not** been run on field data:

```bash
rtk proxy .venv/bin/python -m ml.audit_data --data-root data/raw \
  --manifest data/manifests/calibration.jsonl \
  --manifest data/manifests/smoke.jsonl --manifest data/manifests/final.jsonl \
  --output data/private/phase2/audit.json

rtk proxy .venv/bin/python -m ml.evaluate --mode calibrate --models both \
  --data-root data/raw --manifest data/manifests/calibration.jsonl \
  --all-manifests data/manifests/calibration.jsonl data/manifests/smoke.jsonl data/manifests/final.jsonl \
  --policy-dir data/private/phase2/policies --output-dir data/private/phase2/calibration

rtk proxy .venv/bin/python -m ml.evaluate --mode evaluate --models resnet \
  --data-root data/raw --manifest data/manifests/smoke.jsonl \
  --all-manifests data/manifests/calibration.jsonl data/manifests/smoke.jsonl data/manifests/final.jsonl \
  --policy-dir data/private/phase2/policies --output-dir data/private/phase2/resnet

rtk proxy .venv/bin/python -m ml.evaluate --mode evaluate --models convnext \
  --data-root data/raw --manifest data/manifests/smoke.jsonl \
  --all-manifests data/manifests/calibration.jsonl data/manifests/smoke.jsonl data/manifests/final.jsonl \
  --policy-dir data/private/phase2/policies --output-dir data/private/phase2/convnext
```

Both models receive exactly the same smoke manifest; separate processes make RSS
comparisons more useful. The existing audit reads/checksums/decodes all reserved
images for integrity/leakage; it does **not** run final images through a model
unless `--manifest final.jsonl` is explicitly passed. Do not execute that command
in this model-selection phase or inspect final predictions to tune thresholds.

## Model comparison status

| Requested evidence | ResNet | ConvNeXt |
|---|---|---|
| Field samples evaluated / original labels | 0 / no acquired originals | 0 / no acquired originals |
| Reviewed mappings/exclusions | Metadata proposal only; PHASE2_LABEL_AUDIT.md | Metadata proposal only; PHASE2_LABEL_AUDIT.md |
| Per-class confusion/error analysis | NOT RUN | NOT RUN |
| Accepted precision / correct accepted recall | Undefined; no measured denominators | Undefined; no measured denominators |
| Coverage / abstention | Undefined | Undefined |
| False reassurance / unsupported acceptance | Undefined | Undefined |
| Confidence intervals | Not estimable | Not estimable |
| Actual-image latency / memory | NOT RUN | NOT RUN |
| Qualitative field failures | Not inspected | Not inspected |

Phase 1 synthetic runtime timings and model-card scores are not copied into this
comparison. Softmax scores are not disease probabilities. A 60-image comparison
will remain a feasibility screen, not proof of 90% final precision. Pretraining
overlap and annotation correctness remain unknown for both checkpoints.

## Next milestone

Resolve A/B file access and approved sizes, then perform physical-file inventory,
label/capture review, duplicate grouping and split reservation. Only then run
separate calibration and the identical 60-image smoke comparison, inspect actual
errors, and revise the restricted scope from evidence. Stop before training,
frontend work, deployment or automatic release approval. No commits or pushes.
