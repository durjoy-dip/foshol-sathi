# Phase 8.6 — experimental tomato image assistance

**Decision: FAIL deployment gate — retain research only.** No image classifier is
exposed to farmers. Climate-first multi-crop advice, কৃষি সহায়ক, manual health
observations, calendar, MET compliance, privacy and fallback remain unchanged.
This phase implements and executes a bounded experiment, not an image-diagnosis
feature or a promise of better performance from further training.

## Dataset provenance and audit

| Source | Version / DOI | Attribution | Declared licence / acquisition status |
|---|---|---|---|
| A: Tomato Leaf Disease Classification Dataset | v1, 10.17632/jttrv2w27r.1 | Nure Alam Siddiki Rachin; Nasim Mahmud Likhon; Md Abdullah Hel Baki | CC BY 4.0; user-supplied original archive, title/counts corroborate identity |
| B: High-Resolution Bangladesh Tomato Leaf Dataset | v1, 10.17632/74zvtzx9pr.1 | Puja Bapari; Md Zinnahtur Rahman Zitu; Mst Ummehani | CC BY 4.0 from the previously verified source register; current page retrieval timed out |

Official pages: https://data.mendeley.com/datasets/jttrv2w27r/1 and
https://data.mendeley.com/datasets/74zvtzx9pr/1 . A's version, contributor list and
CC BY 4.0 were re-read. B's current licence page could not be independently
re-read in this session. No new dataset download occurred. Original versions are
user-attested; the archives contain no licence/DOI file or publisher checksum.
Local hashes establish integrity, not publisher authenticity or label correctness.

Actual paths and byte sizes of all **4,002** inventoried images were rechecked.
Original ZIP hashes still match Phase 3:
- A: `7e24afdb81e0b6b0c189c5588fb57571ebe518b873dc5cb9cd8b52bba4a67069`
- B: `f1ce0869ca64772e23e4ec9316f52f8b7ab397aaf17510305942533d7b322e97`

The historical complete audit remains intact: A has 2,995 images; B has 1,007.
There are **77 exact duplicate pairs, 63 across conflicting labels**, and 1,315
exact/perceptual candidate pairs. All non-singleton SHA/pHash<=6 components remain
excluded. No cross-source candidates were found among images whose pHash could
be computed; that does not prove independence. Source B's 270 size/dimension
rejects remain excluded without relaxing the 5 MiB / 12 MP / minimum 256px limits.

All selected research originals were checked again against SHA-256, pHash and the
existing decoder during extraction. That covers **1,993 A + 60 B images**; three
additional non-leaf controls were also decoded. Reserved pixels were not opened.
The other images' full decode audit is historical, not claimed as newly repeated.
See [machine audit](../reports/phase86/dataset_audit.json) and the detailed original
[Phase 3 report](PHASE3_FIELD_RESULTS.md).

Labels remain publisher folder labels, not expert-adjudicated diagnoses or visual
symptom annotations. Exact duplicates across labels are annotation conflicts, not
resolved ground truth. A is uniformly 640×640; B varies greatly and mixes field
backgrounds with cutouts/crops. Farm/leaf/session identifiers are absent. Capture,
geographic authenticity and upstream pretraining overlap remain uncertain.

### Class imbalance and frozen composition

| A original folder | Original count | Train | Validation | New A test | Separate calibration |
|---|---:|---:|---:|---:|---:|
| Bacteiral Spot (original typo retained) | 117 | 34 | 6 | 6 | 40 |
| Early Blight | 524 | 230 | 49 | 49 | 20 |
| Healthy | 380 | 132 | 27 | 27 | 40 |
| Late Blight | 112 | 36 | 7 | 7 | 20 |
| Leaf Miner Flies | 884 | 402 | 85 | 85 | 10 |
| Magnesium Deficiency | 744 | 366 | 78 | 78 | 10 |
| Yellow Leaf Curl Virus | 234 | 99 | 20 | 20 | 10 |
| Total | 2,995 | **1,299** | **272** | **272** | **150** |

The training majority/minority ratio is 402/34 (~11.8). Loss weights use training
class frequencies only; per-class metrics remain essential. Deficiency, pest and
disease names are not merged into a new diagnostic category.

B's original counts remain: Bacterial_Spot 74, Blight_Leaf 53, Fusarium_Wilt 28,
Leaf_Curl 264, Mosaic_Virus 51, Septoria_Leaf_Spot 91, Shot_Hole_Disease 141,
Yellow_Leaf 18 and Disease_Free 287.
The unchanged 60-image B smoke set contains 12 Bacterial_Spot, 12 Disease_Free,
6 Blight_Leaf and five from each other folder. Only Bacterial_Spot → A's
Bacteiral Spot and Disease_Free → Healthy are name-level comparison aliases.
The remaining **36 inputs are unsupported**, including generic blight, leaf curl,
yellow leaf and mosaic. No early/late blight or virus/deficiency equivalence is
invented. “Healthy” is an internal source label, never farmer reassurance.

## Splits, leakage and independence

The new schema/manifests are under `data/manifests/phase86/`; the old strict
manifest/evaluation schemas are unchanged. Seed 20261115. All original A calibration
images were excluded from new training/selection/test. Remaining A singleton groups
were stratified approximately 70/15/15 before inference. No augmented copies or
resized training dataset were created. Paths, labels, group IDs and provenance are
retained; new manifests have fingerprints recorded in the protocol.

Metadata audit found zero known cross-partition hash/group/pHash matches, including
against the original reserve. Selected originals' hashes and pHashes were rechecked.
Hash grouping is only a conservative proxy; same-capture leakage can escape it.

The A test is a **new same-source internal holdout**, not independent Bangladesh
field validation. B is unseen by the new head's training but its 60 smoke images
were already used by this project in Phase 3. It is therefore an **external-source
screen, not a fresh blind independent field test**. No fresh, expert-reviewed,
independent field collection was available. That prerequisite remains unmet.

**All 563 original reserved B images remain uninferred and visually unopened in
this phase.** Their manifest metadata was read only to exclude them. The failed
calibration/external screen did not justify spending this reserve. No original
final-open marker/result was created, and no threshold was tuned on a test set.

## Methodology and actual training

Implemented offline research CLI: `ml.transfer` (`prepare`, `train`, `evaluate`).
It reuses the strict pinned `ml.inference.Classifier`, original image processor,
safe decoder, checksum logic and Wilson-interval helper. It never imports into the
farmer API, fetches weights implicitly or executes Hub code.

- Encoder: existing `neghani/plantvillage-resnet18`, revision
  `e5c713fe76c83137b315696ba4659e3fc6078385`, declared Apache-2.0 in the prior
  register. All pinned config/weight hashes verified. The model card was unavailable
  for a fresh read in this session; no new licence verification is implied.
- All original encoder/classifier parameters frozen; **zero encoder parameters
  trained**. Train only a **512×7 linear head: 3,591 parameters**.
- CPU, float32, two Torch threads. Train-only feature standardization, training
  class-weighted cross entropy, AdamW. Two preregistered candidates: weight decay
  0.0001 or 0.01, learning rate 0.02, 200 full-feature-batch optimization steps.
- Select by A validation macro F1 then cross-entropy. Both had 57.35% validation
  accuracy and macro F1 0.4847; lower-loss weight decay 0.01 was selected.
- Train-only cosine class centers and empirical p95 radii provide an experimental
  distance check. Separate calibration scans fixed score/margin choices; minimum
  20 accepted, observed precision >=90%, recall >=50% required for a research rule.
  **No class qualified: the frozen rule table is empty.** Softmax is not calibrated
  probability, and distance is not a validated leaf/OOD detector.
- Protocol, head SHA-256 and policy were frozen before A test/B/control inference.
  Evaluation uses a one-time marker and refuses silent reruns, even after failure.
- **67.27 seconds** total training-stage runtime, including feature extraction and
  initialization, below the 480-second cap. No full-network fine-tuning, new
  checkpoints downloaded, package installs or repeated search after seeing tests.

The new head is 33,224 bytes in ignored
`models/checkpoints/phase86/head.safetensors`; this excludes the 44.8 MB encoder
and Python/PyTorch runtime. Feature caches remain in ignored data/private/phase86/.
No original checkpoints, images or archives were modified.

## Actual evaluation results

All figures below compare **source labels**, not confirmed disease or agronomic
correctness. Complete per-class precision/recall with denominators and Wilson
intervals, F1 and confusion matrices are in
[the evaluation JSON](../reports/phase86/evaluation.json).
CSV matrices and per-class tables are in reports/phase86/.

| Evaluation scope | Correct / total | Raw accuracy, Wilson 95% | Macro F1 |
|---|---:|---|---:|
| A internal test, all seven labels | 151 / 272 | **55.51% [49.57%, 61.30%]** | **0.4395** (7 classes) |
| B external screen, compatible labels only | 4 / 24 | **16.67% [6.68%, 35.85%]** | **0.1818** (2 classes) |

B's other 36 inputs are evaluated for unsupported acceptance rather than assigned
invented compatible disease labels. Closed-subset B precision excludes them;
[derived full-input metrics](../reports/phase86/analysis.json) and CSV matrices also
show their raw guesses. No all-disease accuracy across ambiguous B folders is claimed.

A test per-class raw metrics:

| Source label | n | Precision | Recall |
|---|---:|---:|---:|
| Bacteiral Spot | 6 | 10.00% | 16.67% |
| Early Blight | 49 | 32.69% | 34.69% |
| Healthy | 27 | 56.76% | 77.78% |
| Late Blight | 7 | 16.67% | 28.57% |
| Leaf Miner Flies | 85 | 70.77% | 54.12% |
| Magnesium Deficiency | 78 | 78.57% | 70.51% |
| Yellow Leaf Curl Virus | 20 | 34.62% | 45.00% |

B bacterial recall was **0/12**; healthy-folder recall **4/12**. Among the compatible
24 inputs, healthy precision was 4/10 (40%); across all 60 it was 4/20 (20%).
**16/48 nonhealthy-folder B images were raw-guessed Healthy.** Those guesses were
never accepted or exposed to farmers. Class supports are small and label quality
uncertain; Wilson intervals assume independent samples despite unknown captures.

### Baselines with explicit denominators

| Method | A test | B compatible 24 |
|---|---|---|
| Frozen-embedding nearest centroid | 105/272 = 38.60%, macro F1 0.3573 | 6/24 = 25%, macro F1 0.3158 |
| Newly trained linear head | 151/272 = 55.51%, macro F1 0.4395 | 4/24 = 16.67%, macro F1 0.1818 |
| Original pinned ResNet | 6/109 = 5.50%, on its five name-compatible A classes only | 0/24 |
| Historical ConvNeXt (Phase 3 artifact; not rerun) | Not compared across incompatible A classes | 8/24 = 33.33% |

For an equal A scope, the new head matched 50/109 (45.87%) on those same five
compatible classes. Raw predictions outside the compared scope count as errors.
Improvement within A does not generalize to B; the head underperforms the simple
centroid on B. No architecture or model is approved on these results.

### Abstention, unsupported images and non-leaf controls

The frozen rule set accepts **0/272 A, 0/60 B and 0/3 controls**. B coverage is
0% [0%, 6.02%]; accepted precision is **undefined (0 accepted)**. Correct accepted
recall is zero; unsupported acceptance is 0/36 [0%, 9.64%]. This is universal
abstention, not successful visual assistance or proof of OOD discrimination.

Three verified-link Wikimedia thumbnail requests returned 403. Those requests
stopped; no alternate access route was used. Instead, existing local Ubuntu
wallpapers provided two non-leaf photographs and one illustration, with CC BY-SA
4.0 author/notice verified in the installed package's copyright file. Bounded
<=960px JPEG derivatives, source hashes, credits and modifications are recorded in
[control_sources.json](../reports/phase86/control_sources.json). They were not used
for model selection or threshold fitting and are not field-validation photographs.
The derivatives remain ignored, with attribution preserved for any future sharing.

| Non-leaf control | Credit | Raw guess / uncalibrated score | Frozen decision |
|---|---|---|---|
| Clouds/reflection photograph | Tibor Mokánszki | Late Blight / 0.6469 | Rejected |
| Aurora photograph | Hajime Mizuno | Healthy / **0.9986** | Rejected |
| Numbat illustration | João Amaral | Healthy / 0.7653 | Rejected |

The high raw aurora score demonstrates that a softmax cutoff alone is unsafe.
Three obvious controls are inadequate for crop/leaf screening: 0/3 accepted still
has a 95% upper false-accept bound of about 56%. No actual other-crop leaf controls
or representative farmer OOD collection was available. Quality-degraded field
accuracy, mixed leaves and nuanced unsupported symptoms remain unvalidated.

### CPU measurements

Eight warm actual-photo measurements gave median **38.6 ms**, p95 **53.2 ms**
for hash/decode/pHash/preprocess/encoder/head on CPU, with two Torch threads.
This is a small CLI sample, not HTTP/browser latency, a load test or a controlled
speed comparison against Phase 3. Training peak process RSS was **653 MiB**;
evaluation peak **944 MiB**, including imports, image allocations and batches.
These are process high-water marks, not isolated model memory. A 512 MiB service
budget would be inappropriate for this research process. The farmer app does not
load it. Exact environment/package/code/head hashes are in environment.json.

## Deployment gate and product decision

**FAIL / RESEARCH ONLY**, for numerical and evidence reasons:
- No independently reviewed visual-pattern labels or intended-use adjudication.
- No new blind, independent field source; known external screen is poor.
- No calibration class qualified. No accepted output, undefined accepted precision
  and no useful coverage. None meets the preregistered external precision lower
  confidence bound >=90% plus correct accepted recall >=50% requirement.
- Non-leaf sample is tiny; other-crop/representative OOD evidence is absent.
- Unknown capture/pretraining overlap and source label conflicts remain.

Therefore there is **no farmer image-upload/classification feature**, no hidden
image-based recommendation signal, no healthy reassurance and no new mapping from
model classes to advice cards. Manual crop-health observations and their existing
cited precautions remain usable for all supported crops. The existing backend's
legacy optional-photo endpoint still validates and discards photographs without
model analysis; no retention or diagnostic capability was added. This follows the
requested failed-gate branch rather than presenting a cosmetic or unsafe feature.
No further training is recommended for the preliminary demo on this evidence.

## Verification and manual testing

- Baseline **203 Python tests** passed before work; final **215 pass**, including
  12 new classifier/split/metric/abstention tests.
- **49 browser checks pass** across desktop/mobile: existing climate/assistant/
  crop/calendar/corrective workflows, explicit fallback and new tests that health
  guidance remains manual/advisory for tomato, Aman and potato after gate failure.
- Production build and Ruff pass. API/frontend source, knowledge and weather
  configuration remain unchanged. Unit tests force vision construction to fail
  and confirm all crop advice and transient photo validation still work.
- Historical evidence, manifests and original checkpoint hashes are protected;
  original ZIP hashes match. No reserved pixels were decoded/inferred.
- New verification artifacts are isolated in reports/phase86/. No automatic
  commits, pushes, purchases, external deployment or Phase 9 work.

Run the existing app from `/home/spidey/foshol-sathi`:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8767 --no-access-log
```

Open http://127.0.0.1:8767 . Existing ignored `.env` supplies previously accepted
MET settings; no new credentials are required. Keep one worker. Manual checks:

1. Select district, tomato and a stage; leave observations empty. Submit and
   confirm weather periods, source-backed precautions and AI/fallback status.
2. Open `/#/health`, select tomato and a manual symptom. Submit. Confirm source
   references and “রোগ নির্ণয় করা হয়নি”; there must be no new image-analysis picker.
3. Repeat with Aman/potato. Check that tomato-specific advice does not leak.
4. In কৃষি সহায়ক, repeat “সেচ কখন দেব?” → “মাটি এখন শুকনো। কী করব?”; confirm
   the corrected context behavior. Model image weights are not needed.
5. Inspect research results/CSV matrices and the empty frozen rule table. Do not
   narrate raw research labels or the OOD score as farmer-facing capability.

Engineering checks:
```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check ml services tests reports/phase86/run_browser.py
rtk proxy npm --prefix apps/web run build
# Stop only your own server on 8767 first; starts fresh rate-limited local processes:
rtk proxy .venv/bin/python reports/phase86/run_browser.py
```

Original research commands executed in order:
```bash
rtk proxy .venv/bin/python -m ml.transfer prepare
rtk proxy .venv/bin/python -m ml.transfer train
rtk proxy .venv/bin/python -m ml.transfer evaluate
```

These deliberately refuse overwriting completed manifests/training or reopening
evaluation. Do not delete the marker to retune/retest. Protocol/settings, exact
manifests, head hash and predictions support audit/reproduction in a separately
preregistered clean experiment; no data/model download is implicit.

Remaining evidence needed for any future deployment attempt: expert-reviewed
visual-pattern annotations, documented fresh field sources/capture groups and
rights-cleared other-crop/non-leaf controls. Preserve the original reserve and
freeze a justified policy before any future one-time final test. These are not
blockers for the existing climate-first demonstration. No measured farmer outcome,
disease detection or validated image-assisted symptom capability can be claimed.
