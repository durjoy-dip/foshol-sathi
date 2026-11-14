# Candidate Data and Model Sources — Verify Before Use

This is a research shortlist, NOT a statement that any candidate has been downloaded, validated or approved for a specific production use. Confirm current licenses, class definitions, image provenance, terms, and practical download access. Keep large raw data, checkpoints, and personal farmer images outside Git.

## Priority A — Bangladesh field-domain tomato image datasets
1. **Tomato Leaf Disease Classification Dataset** (2025, 2,995 images, seven labeled categories including Healthy, Early Blight, Late Blight, Bacterial Spot, Yellow Leaf Curl Virus, Leaf Miner Flies, Magnesium Deficiency). Mendeley Data CC BY 4.0. https://data.mendeley.com/datasets/jttrv2w27r/1 . Candidate main local-domain benchmark and/or training/fine-tuning source. Check duplicates, category sizes, capture grouping, file access and label mapping before use.
2. **A High-Resolution Image Dataset of Tomato Leaves from Bangladesh** (2025, 1,007 field images from Pirojpur; eight reported disease subclasses plus healthy). Mendeley Data CC BY 4.0. https://data.mendeley.com/datasets/74zvtzx9pr/1 . Possible independent validation dataset. IMPORTANT: class names like "Blight Leaf" and "Yellow Leaf" are not necessarily identical to particular disease labels in other datasets. Map only expert-justified overlapping classes.
3. **Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment** (2024, 1,028 Bangladesh images, healthy vs diseased, region annotations). Mendeley Data CC BY 4.0. https://data.mendeley.com/datasets/rnbsw72zb5/1 . Useful for binary healthy/unhealthy and robustness checks; cannot validate specific disease-class predictions as though it had those labels.

## Priority B — supplemental training or domain-shift benchmarks
4. **PlantDoc classification dataset** (2,598 mixed-species, web-scraped/in-field-style photos). Repository CC BY 4.0 but provenance of web-scraped photographs requires caution. https://github.com/pratikkayal/PlantDoc-Dataset . Verify its tomato class coverage and images before use.
5. **PlantVillage** (large multi-crop leaf-image dataset with lab-style backgrounds). Hugging Face dataset card CC BY-SA 3.0; review derivative conditions and grouped splits. https://huggingface.co/datasets/mohanty/PlantVillage . NOT sufficient as the sole evidence of Bangladeshi field accuracy.

## Candidate pretrained vision baselines — do not choose without tests
A. `ixrbhii/tomato-disease-convnext` (tomato classifier, model card CC BY 4.0, claims 13 classes; model card warns about lower field-photo performance). https://huggingface.co/ixrbhii/tomato-disease-convnext
B. `neghani/plantvillage-resnet18` (38 PlantVillage classes, Apache-2.0 model card; reports training with PlantDoc for some classes). https://huggingface.co/neghani/plantvillage-resnet18

Compare models on the SAME independently held-out, mapped Bangladesh field subset before choosing. A reported card score is not this project's measured score. Check size, CPU inference latency, available disk/RAM, dependencies and terms.

## Weather (secondary feature only)
- **Open-Meteo** official documentation https://open-meteo.com/en/docs and project https://github.com/open-meteo/open-meteo . Document limits, attribution and commercial-use conditions. Never call synthetic values "live weather". Use coarse location, and make forecast failure non-blocking.

## Agricultural knowledge
Use authoritative Bangladesh agricultural extension or recognized agronomic sources with provenance and permissible access. Verify exact source pages/URLs and review diagnoses/actions for the supported conditions. No unsourced pesticide names, dosage schedules, guarantees, or invented references.

## Data handling requirements
- Keep `data/raw/`, `data/processed/`, `models/checkpoints/`, `.env*`, and uploads out of Git (except sample config files and documentation).
- Record URL, version/DOI, license, permissions, attribution, class mapping, and download date for every chosen source.
- Avoid data leakage: no duplicate images or same-leaf near-duplicates across train and test; preserve provided train/test splits where appropriate; do not tune on final independent held-out images.
- Report per-class metrics and critical failure examples; design an abstention/unknown outcome based on evaluated thresholds, not an arbitrary percentage.
