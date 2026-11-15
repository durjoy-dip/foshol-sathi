# Image manifests

Phase 3 actual-image manifests are frozen in `data/manifests/phase3/`: 150 A
calibration images, 60 B smoke images and 563 B images reserved from inference.
See docs/PHASE3_FIELD_RESULTS.md for exclusions, seed, label-review limits and
why these are not expert-confirmed independent ground truth. Do not overwrite
them or infer reserved images. Actual command lines: reports/phase3/commands.txt.

All manifests are
UTF-8 JSONL; pass a separate `--data-root`. Each row requires exactly these strings:

```json
{"sample_id":"primary-bacterial-001","relative_path":"primary/001.jpg","source_id":"jttrv2w27r","source_version":"1","source_label":"Bacterial Spot","evaluation_label":"bacterial_spot","group_id":"reviewed-capture-group-001","split":"calibration","sha256":"REPLACE_WITH_ACTUAL_64_CHARACTER_SHA256","licence_url":"https://creativecommons.org/licenses/by/4.0/"}
```

This is a schema illustration, not an existing image or valid benchmark row.
Splits: `calibration`, `smoke`, `final`. Evaluation labels: `bacterial_spot`,
`healthy_appearance`, `early_blight`, `late_blight`, `unknown`, `unhealthy`.
Use unknown for other crops, unrelated photos, unsupported or ambiguous symptoms;
unhealthy preserves binary diseased annotations without inventing a diagnosis.
Use a separate source_id per challenge stratum for stratified abstention reporting.
Specific labels require exact approved source aliases. Never map Blight Leaf,
Yellow Leaf, Leaf Curl, Diseased or D to a specific condition.

Keep group_id stable for the same leaf/capture sequence within a source; review
sequences across sources too. Never assign per-image groups to hide related
captures. Store sensitive manifests in ignored data/private/, not Git.

Partition before inference with seed **20261114**, at group level. Freeze all
three manifests. The tools check hashes and cross-split groups/perceptual matches.
Cross-split near-matches block inference; review and regroup or remove affected
samples. Within-split near-matches are reported for human inspection. Perceptual
hashes cannot establish true field or pretraining independence.

Historical proposed smoke composition, superseded for Phase 3 by the actual-file
constraints documented above: 24 primary images (6 each bacterial, healthy, early and late blight),
16 Pirojpur images (8 bacterial, 8 healthy), 20 challenge images (4 each other
crop, unrelated, poor quality, unsupported tomato, ambiguous/mixed). This becomes
model-selection data; it is not an untouched general accuracy benchmark.

Calibration target: at least 20 per primary class above plus separate negative
controls. Final target: all eligible remaining Pirojpur bacterial images, at least
100 healthy, 100 other-condition images and 40 fresh challenge images, subject to
nonduplicate availability. Preserve the optional binary dataset's provided split.

Acquire only licensed files after checking sizes, provenance and annotations.
Mendeley landing pages loaded during planning, but file-list requests returned
403. Actual download success and archive layout remain unverified. No automated
dataset acquisition or access-control bypass is provided. Synthetic test fixtures
are never agricultural evidence.


## Phase 8.6 research-only partitions

`data/manifests/phase86/` is a **separate research schema**, not an extension or
relaxation of the legacy strict evaluator schema above. Use `ml.transfer`, not
`ml.evaluate`, for these manifests. Each row preserves source ID/version/label,
relative path, original bytes/hash/pHash/group and licence URL, and adds
`partition` and `research_label` (nullable for unsupported B labels).

Partitions: train 1,299 A; validation 272 A; calibration the existing 150 A;
source_test 272 A; external_screen the previously seen 60 B smoke images.
A uses its seven original folder labels only. Bacterial_Spot and Disease_Free are
name-level aliases to A's Bacteiral Spot/Healthy; all other B labels remain
unsupported. No generic blight/leaf-curl/yellow-leaf disease mapping is inferred.

Protocol, sample fingerprints and policy were frozen before new test inference.
Source A test is an internal same-source split. Source B is an external-source
screen previously seen by the project, not a fresh blind field benchmark.
**All 563 original reserved B images remain unopened for inference.** Do not
relabel, reselect or open them to improve this failed experiment. The Phase 8.6
classifier is research only; no farmer-facing conditions were approved.
