# Phase 2 source-to-model label review

This is a **metadata-level mapping proposal**, not an image/annotation audit.
Original model strings below were read from the committed pinned model lock.
Source strings/counts are landing-page descriptions, not verified directory names.
Neither labels nor image content have been reviewed by an agronomist.
`ml/class_map.json` and the two adapters remain unchanged.

Only bacterial_spot and healthy_appearance are existing release candidates;
calibration never approves release. Early/late blight are research labels only.
An original model label existing does not establish its field accuracy or the
validity of the source annotation. Unsupported means excluded from accepted MVP
findings, not proof that the photograph lacks disease.

## Candidate A — jttrv2w27r, version 1

| Source label (declared count) | ResNet ORIGINAL label | ConvNeXt ORIGINAL label | Decision |
|---|---|---|---|
| Bacterial Spot (117) | `Tomato___Bacterial_spot` | `Bacterial Spot` | Exact name-level match; candidate bacterial_spot after image/label review |
| Healthy (380) | `Tomato___healthy` | `Healthy` | Candidate healthy_appearance; never certify a healthy plant |
| Early Blight (524) | `Tomato___Early_blight` | `Early Blight` | Defensible research comparison; unsupported for accepted MVP output |
| Late Blight (112) | `Tomato___Late_blight` | `Late Blight` | Defensible research comparison; unsupported for accepted MVP output |
| Yellow Leaf Curl Virus (234) | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | `Yellow Leaf Curl Virus` | Candidate semantic research overlap only; no enabled alias/output; verify actual label definition |
| Leaf Miner Flies (884) | None | `Leaf Miner` (conditional overlap) | Unsupported; matching pest identity/symptom definition not established |
| Magnesium Deficiency (744) | None | None | Unsupported by both models |

## Candidate B — 74zvtzx9pr, version 1

| Source label (declared count) | ResNet ORIGINAL label | ConvNeXt ORIGINAL label | Decision |
|---|---|---|---|
| Disease-Free (287) | `Tomato___healthy` | `Healthy` | Existing name-level healthy_appearance alias; review image labels |
| Bacterial Spot (74) | `Tomato___Bacterial_spot` | `Bacterial Spot` | Candidate exact-label validation after review |
| Fusarium Wilt (28) | None | `Fusarium Wilt` | Name-level research overlap for ConvNeXt only; unsupported for MVP |
| Blight Leaf (53) | No defensible exact match | No defensible exact match | Ambiguous; never map to either early or late blight |
| Septoria Leaf Spot (91) | `Tomato___Septoria_leaf_spot` | `Septoria Leaf Spot` | Name-level research overlap; unsupported for MVP |
| Mosaic Virus (51) | `Tomato___Tomato_mosaic_virus` (conditional) | `Mosaic Virus` | Broad source name does not establish a specific virus; excluded from exact cross-model scoring and MVP |
| Yellow Leaf (18) | None defensible | None defensible | Ambiguous symptom; never infer TYLCV or magnesium deficiency |
| Shot Hole Disease (141) | None | None | Unsupported; annotation definition also requires review |
| Leaf Curl (264) | None defensible | None defensible | Ambiguous; never equate with Yellow Leaf Curl Virus |

## Candidate C — rnbsw72zb5, version 1

| Source label (declared count) | ResNet ORIGINAL label | ConvNeXt ORIGINAL label | Decision |
|---|---|---|---|
| Healthy / H (486) | `Tomato___healthy` | `Healthy` | Binary healthy-appearance candidate only after inspecting region/image annotations; H is not currently an approved alias |
| Diseased / D (546) | No single disease label | No single disease label | Use unhealthy for binary false-reassurance checks only; never specific disease scoring |

C's text-region annotations may not support unconditional image-level labels.
Inspect every proposed conversion, retain original annotations and document the
rule before use. Do not silently add H as an alias or relabel D as bacterial spot.

## Pending physical-file audit

Not performed: actual class distributions, checksums, decode integrity, image
formats, class-folder agreement, label ambiguity, same-leaf/capture groups,
perceptual/exact duplicates or cross-source overlap. Capture groups must preserve
acquisition provenance; group membership cannot be inferred reliably from random
filenames. Human review is needed. Different DOI/authors do not prove independence
from model training, especially the unpublished field-photo training component.
