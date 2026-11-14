# Phase 3 — actual Bangladesh-image feasibility screen

Date: **15 November 2026, Asia/Dhaka**. Decision: **PIVOT to advisory-first Crop Guardian**.

Neither checkpoint supports a disease-specific release on this evidence. Keep
**all diagnostic conditions, including healthy reassurance, disabled**. The
alternative is an honest photo → actual ML inference → explicit unknown → cited
Bangla precautions/expert referral workflow. Do not market this as successful
disease identification. This is an early AI-assisted prototype and a negative
validation result, not a validated agronomic service.

## 1. Acquisition, extraction and provenance

The user supplied these local archives. Version/DOI association is user-attested;
matching folder distributions corroborate identity but do not cryptographically
authenticate the download. Neither archive contains a README, DOI record or licence
file. CC BY 4.0 and contributor attribution remain the publisher declarations in
SOURCE_REGISTER. Original archives were retained byte-for-byte unchanged.

| Artifact | Format | Archive bytes | Declared extracted bytes |
|---|---|---:|---:|
| Tomato Leaf Disease Classification Dataset.zip | ZIP; 2,995 JPEG members | 285,706,439 | 286,185,319 |
| A High-Resolution Image Dataset of Tomato.zip | ZIP; one RAR member | 777,255,074 | 777,648,174 |
| TOMATO_LEAF_DATASET.rar inside B | RAR; 1,007 images plus 11 directories | 777,648,174 | 781,336,173 |

Outer archive SHA-256:

```text
A  7e24afdb81e0b6b0c189c5588fb57571ebe518b873dc5cb9cd8b52bba4a67069
B  f1ce0869ca64772e23e4ec9316f52f8b7ab397aaf17510305942533d7b322e97
RAR a8bdcfa949fad6292f0a81dad44eaba660c76a749f56b73cf8b12c6b649d0286
```

About 1.85 GB of additional space was required, including B's nested RAR.
Approximately 14 GB was free initially. No redundant image dataset copies,
normalizations, package downloads or network acquisition were needed. ZIP used
Python's standard library; RAR used the existing Ubuntu libarchive.so.13 through
a bounded reader. All archive payloads streamed without CRC/libarchive read errors.

Preflight rejected absolute/parent/Windows paths, links, special/encrypted entries,
duplicate paths and unexpected extensions. Limits: 20,000 entries, 1 GiB/member,
4 GiB total, expansion ratio 200 and 1 GiB free-space reserve. Extraction used new
ignored directories under data/raw/. Original and nested archive hashes are in
reports/phase3/summary.json; detailed receipts remain in data/private/phase3/.

## 2. Actual image audit

Every class total matches the published count. Original folder strings are kept,
including A's typo **Bacteiral Spot** and B's underscores. A contains 2,995 JPEGs,
all **640×640**; the local originals therefore do not substantiate an unspecified
high-resolution claim beyond that size.
B contains **816 JPEGs and 191 PNGs**; widths range 91–8,160 and heights 131–6,991
(these extrema need not belong to the same image).

| Source | Original folder | Actual | Upload/decode eligible |
|---|---|---:|---:|
| A | Bacteiral Spot | 117 | 117 |
| A | Early Blight | 524 | 524 |
| A | Healthy | 380 | 380 |
| A | Late Blight | 112 | 112 |
| A | Leaf Miner Flies | 884 | 884 |
| A | Magnesium Deficiency | 744 | 744 |
| A | Yellow Leaf Curl Virus | 234 | 234 |
| B | Bacterial_Spot | 74 | 56 |
| B | Blight_Leaf | 53 | 49 |
| B | Fusarium_Wilt | 28 | 28 |
| B | Leaf_Curl | 264 | 235 |
| B | Mosaic_Virus | 51 | 44 |
| B | Septoria_Leaf_Spot | 91 | 78 |
| B | Shot_Hole_Disease | 141 | 128 |
| B | Yellow_Leaf | 18 | 18 |
| B | Disease_Free | 287 | 101 |

All **3,732 eligible originals decoded successfully**. B's **270 excluded files**
were rejected by existing safety limits: 190 below the 256-pixel short-edge limit,
77 rejected at the pixel-count limit, and 3 at the byte-size limit before pixel
decoding. Some limits overlap; these are first-failure counts. Header inspection
alone used a separate bounded 64 MP allowance; inference still uses the unchanged
12 MP, 5 MiB limits. Excluded pixels were not fully decoded and must not be called
corrupt or validated. There were no other observed unreadable eligible files.

Visual engineering review of the 60 smoke thumbnails found mixed field backgrounds
and white-background leaf cutouts, plus similar-looking symptoms across folder
labels. This is not expert adjudication. Local files do not prove that every
photograph was captured in Bangladesh or that the diagnosis/crop label is correct.

### Duplicate and capture concerns

- **77 exact duplicate pairs**, all within B; **63 pairs cross class labels**.
  For example, identical 163.jpg and 426.jpg occur in Blight_Leaf and Fusarium_Wilt;
  identical 115.jpg occurs in Bacterial_Spot and Leaf_Curl. Filenames alone were
  never used as proof: these examples are byte-hash matches.
- **1,315 exact-or-pHash≤6 candidate pairs** in total. Many perceptual matches may
  be false positives; none are claimed to be confirmed same-leaf captures.
- A: 1,002 images in non-singleton components; B: 169. Exclude every such component
  from this bounded screen, rather than resolving conflicts using model outputs.
- No cross-source exact matches or eligible-image pHash≤6 pairs were found.
  pHash was not computed for the 270 safety-rejected originals, and view-angle or
  colour changes can escape it. This is not proof of cross-source independence.
- No original leaf/session/farm capture IDs were supplied in the archives.
  Camera/EXIF timestamps were not used as verified grouping evidence. Image-group
  independence remains unknown even after conservative hash exclusions.

Full per-file hashes, dimensions, first-failure reasons, pair candidates and groups
are in ignored `data/private/phase3/inventory.json`. Counts were audited before
inference. No model output was used to relabel, choose or remove smoke images.

## 3. Original-label compatibility

Interpretation is name-level compatibility, not a confirmed diagnosis. All
release candidates failed this screen; “candidate” below never enables release.

| Actual source class | ResNet original label | ConvNeXt original label | Interpretation / mapping justification |
|---|---|---|---|
| A Bacteiral Spot; B Bacterial_Spot | Tomato___Bacterial_spot | Bacterial Spot | Bacterial-spot candidate; explicit spelling/underscore aliases corroborated by publisher class/count; agriculturist review absent |
| A Healthy; B Disease_Free | Tomato___healthy | Healthy | Healthy-appearance candidate; not proof of a disease-free plant |
| A Early Blight | Tomato___Early_blight | Early Blight | Specific name overlap; research comparison only |
| A Late Blight | Tomato___Late_blight | Late Blight | Separate specific name overlap; research only |
| A Yellow Leaf Curl Virus | Tomato___Tomato_Yellow_Leaf_Curl_Virus | Yellow Leaf Curl Virus | Conditional semantic overlap; unsupported in candidate-output policy |
| A Leaf Miner Flies | None | Leaf Miner | Conditional pest overlap; exact pest/annotation definition unknown; unsupported |
| A Magnesium Deficiency | None | None | Nutrient condition, not a pathogen diagnosis; unsupported |
| B Blight_Leaf | No exact match | No exact match | Ambiguous generic blight; never early/late conversion |
| B Fusarium_Wilt | None | Fusarium Wilt | Name overlap for ConvNeXt only; unsupported for policy |
| B Leaf_Curl | No defensible exact match | No defensible exact match | Symptom; never automatically TYLCV |
| B Mosaic_Virus | Tomato___Tomato_mosaic_virus (conditional) | Mosaic Virus | Broad source name cannot establish a particular virus; unsupported |
| B Septoria_Leaf_Spot | Tomato___Septoria_leaf_spot | Septoria Leaf Spot | Name overlap; unsupported for candidate policy |
| B Shot_Hole_Disease | None | None | Unsupported; source annotation definition uncertain |
| B Yellow_Leaf | None defensible | None defensible | Symptom; never virus or magnesium-deficiency conversion |

Only the three actual bacterial/healthy folder aliases were added to class_map.
Original source strings remain in manifests/results. All other nonhealthy folders
receive **unhealthy** for binary false-reassurance checking, including nutrient or
ambiguous symptom conditions. This does not equate nutrient deficiency with an
infectious disease. Disease-specific scores are never computed from these broad
labels. The original-label confusion matrices preserve each model's full taxonomy.

## 4. Frozen split and leakage audit

Seed **20261114**; sample only upload-eligible singleton groups. Source A provides
calibration; B provides smoke and the reserved set. Selection used neither scores
nor visual ease. This differs from the earlier hypothetical smoke composition
because actual duplicate/size constraints and available sources are now known.

| Split | Source | Actual composition |
|---|---|---|
| Calibration, 150 | A only | 40 bacterial, 40 healthy, 20 early blight, 20 late blight, 10 each leaf miner/magnesium deficiency/YLCV |
| Smoke/model selection, 60 | B only | 12 bacterial, 12 healthy, 6 generic blight, 5 each of its six other nonhealthy folders |
| Reserved, 563 | Remaining eligible B singletons | 27 bacterial, 89 healthy, 447 unsupported/nonhealthy |

The exact manifests and fingerprints are in data/manifests/phase3/. The joint audit
passed: **773 samples, zero cross-split exact, pHash≤6 or assigned-group matches**.
Reserved images were inspected for integrity/leakage only, never inferred or used
to tune policy. No final-open marker was created. This is a **reserved external
source subset**, not a proven independent gold-standard holdout. It inherits B's
label and unknown-capture issues and shares source B with model-selection images.

No unrelated images, other crops or deliberately degraded originals were provided.
Thus the unsupported-condition test is real but general OOD/rejection performance
is **not tested**. The screen is conditional on upload eligibility and strong
duplicate exclusions; it is not representative of all source images or farmers.
Do not add generated controls or silently count them as field photographs.

Model training provenance remains incomplete: ResNet metadata references
PlantVillage/Cropped-PlantDoc; ConvNeXt references LeafNet plus private field images.
No complete upstream image-hash manifest was available for comparison. No new
web requests or large training-data acquisition was undertaken. Consequently,
training overlap cannot be ruled out for either checkpoint.

## 5. Measured model comparison

Both pinned checkpoints used exactly the same 60-image manifest. Preprocessing and
weights were preserved. Calibration rules were fitted only on the separate A set;
no thresholds were adjusted after seeing B. ResNet qualified **no rules** under
the existing calibration criteria. ConvNeXt qualified only healthy_appearance at
score ≥0.45 and margin ≥0.20: 23 correct / 25 accepted on calibration. Neither
qualified bacterial_spot. That calibration finding did not generalize to B.

| Smoke measure | ResNet | ConvNeXt |
|---|---:|---:|
| Raw bacterial top-1 match / source bacterial | 0/12 | 3/12 |
| Raw healthy top-1 match / source healthy | 0/12 | 5/12 |
| Accepted findings | 0/60 | 15/60, all healthy_appearance |
| Accepted precision | Undefined, 0 accepted | **5/15 = 33.3%** [15.2%, 58.3%] |
| Correct accepted bacterial recall | 0/12 | 0/12 |
| Correct accepted healthy recall | 0/12 | **5/12 = 41.7%** [19.3%, 68.0%] |
| Coverage | 0/60 = 0% [0%, 6.0%] | 15/60 = 25% [15.8%, 37.2%] |
| Abstention | 60/60 = 100% [94.0%, 100%] | 45/60 = 75% [62.8%, 84.2%] |
| Nonhealthy accepted as healthy | 0/48 [0%, 7.4%] | **10/48 = 20.8%** [11.7%, 34.3%] |
| Unsupported-condition acceptance | 0/36 [0%, 9.6%] | **8/36 = 22.2%** [11.7%, 38.1%] |

Brackets are 95% Wilson intervals, with independent-sample assumptions that
unverified capture grouping can violate. Every zero accepted bacterial precision
is undefined, not 0% or 100%. For accepted recall 0/12, Wilson interval is
[0%, 24.2%]. Supported-class raw recall intervals: ResNet 0/12 [0%,24.2%];
ConvNeXt bacterial 3/12 [8.9%,53.2%], healthy 5/12 [19.3%,68.0%]. All denominators
and additional raw precision/F1 are preserved in the machine reports. Do not
compute meaningful raw F1 for the broad unhealthy placeholder as if it were a
model disease class. No overall disease accuracy across ambiguous folders is claimed.

### Accepted-output confusion matrix

| Source evaluation label | ResNet unknown | ConvNeXt healthy | ConvNeXt unknown |
|---|---:|---:|---:|
| bacterial_spot, 12 | 12 | 2 | 10 |
| healthy_appearance, 12 | 12 | 5 | 7 |
| unsupported/nonhealthy, 36 | 36 | 8 | 28 |

No bacterial finding was accepted by either model. This explains ResNet's zero
false reassurance: **complete abstention**, not accurate diagnosis. In raw output,
ResNet assigned many tomato-labelled images to other crops; that does not establish
that the source crop label was wrong. It demonstrates an unreliable crop gate.

### Qualitative failure evidence

ConvNeXt sample `74zvtzx9pr-b71d753b1600b084ce0d`, source Bacterial_Spot, was
accepted as Healthy with raw score 0.8855. Another bacterial-labelled sample,
`74zvtzx9pr-c85b6fb55a54d471051e`, was accepted as Healthy at score 0.9668.
`74zvtzx9pr-fea86dba38dc62d3bf00`, source Leaf_Curl, was accepted as Healthy at
score 0.9113. These are uncalibrated model scores, not probabilities of health.
All five Mosaic_Virus smoke images were raw-predicted Healthy; original-label
counts and all ten false-healthy cases are in summary.json. Similar curl/mottling
appear across labels in the contact sheets, and some healthy-labelled inputs are
cutouts. No visual review establishes the actual disease behind any failure.

Private contact sheets: data/private/phase3/smoke-contact-{0,30}.jpg. All 60
thumbnails were inspected for engineering context, without label corrections.
Hash IDs map to immutable smoke originals through the manifest. No final images
were visually inspected for error-driven changes or model predictions.

## 6. Actual-photo CPU performance

| Measurement | ResNet | ConvNeXt |
|---|---:|---:|
| Model load in measured smoke process | 1.955 s | 1.557 s |
| First preprocess/forward | 0.054 s | 0.123 s |
| Warm preprocess/forward p50 / p95, 59 samples | 0.062 / 0.112 s | 0.133 / 0.211 s |
| Decode→result p50 / p95, 60 samples | 0.084 / 0.174 s | 0.152 / 0.229 s |
| Linux process peak RSS | 624,799,744 bytes (~596 MiB) | 780,759,040 bytes (~745 MiB) |

Laptop i5-1335U, two Torch threads, separate model processes, CPU only. RSS includes
joint data-audit image allocations and imports; it is not isolated model memory.
These are observed CLI times, not API/mobile/network latency or a load test. Some
audit processes ran concurrently, so timings are not controlled benchmarks.

One initial standalone audit was terminated with exit 143 before producing a
report; the cause was not established. The successful retry preserves every
hash/schema/decoder/pHash check. Repeated decoding was removed from the audit path
and pHash distance uses equivalent integer bit counts. Calibration and smoke runs
completed successfully. No failed or partial model run was substituted for a result.

## 7. Reproduction and next implementation decision

Verification: **19 baseline tests passed before changes; 29 tests passed after**
the ingestion and audit changes. Ruff lint/format and whitespace checks passed.
Artifact hashes, identical smoke sample ordering/fingerprint, and absence of final
evaluation markers/results were checked. Original archives, extracted images and
private inventories are ignored. No training, model fine-tuning, frontend build,
deployment, commits or pushes were performed.

Tools added: `ml.ingest`, `ml.field_data`, `ml.field_splits`, `ml.field_report`.
Do not re-extract into existing directories or overwrite frozen manifests.
Original local inventory and full archive receipts remain ignored. Portable
calibration/smoke reports and research policies are under reports/phase3/;
summary.json records artifact hashes and the identical smoke-manifest fingerprint.
Never reuse the ConvNeXt healthy research rule as a production release policy.

```bash
rtk proxy .venv/bin/python -m ml.field_data
rtk proxy .venv/bin/python -m ml.audit_data --data-root data/raw \
  --manifest data/manifests/phase3/calibration.jsonl \
  --manifest data/manifests/phase3/smoke.jsonl --manifest data/manifests/phase3/final.jsonl \
  --output data/private/phase3/split-audit.json
```

For each model, calibration and smoke commands are in reports/phase3/commands.txt.
They explicitly exclude final images from inference. The split builder refuses
to overwrite its directory; this prevents inadvertent re-selection. Do not erase
or alter existing evidence merely to rerun an experiment.

**No conditions are enabled for the MVP.** All diseases, pests, nutrient
deficiencies and “healthy” reassurance remain excluded. Do not train or fine-tune
before submission. Additional data/label experiments must not consume the remaining
five days. An agronomist review and rights-cleared other-crop/unrelated controls
would be needed before any renewed detection claim; they are not required to
build the truthful advisory-first demonstration.

Use the stable advisory-only interface and next implementation prompt in
PHASE3_API_CONTRACT.md. The safe engineering default is the smaller/faster ResNet
for actual ML execution with an empty release allowlist; it is **not an accuracy
winner**. The model's raw condition/crop guesses stay internal. Explain the
limitation in the competition video and show abstention as an actual result.
