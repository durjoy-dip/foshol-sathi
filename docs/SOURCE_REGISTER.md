# Source register

## Phase 4 advisory sources — 2026-11-15

Dataset/model-diagnosis evidence below is preserved. New app-only sources:

- https://extension.umd.edu/resource/bacterial-diseases-tomato — University of
  Maryland Extension, “Management”; page updated February 20, 2023. Re-read on
  November 15. Only short original Bangla paraphrases of wet-foliage, overhead
  watering and crowding precautions; no photographs, chemicals or rates copied.
- https://www.bamis.gov.bd/crops/view/13 — DAE/BAMIS tomato page, সেচ. Re-read on
  November 15. Waterlogging/channel-irrigation precautions only; unrelated/copy
  editing issues and chemical instructions excluded.
- https://huggingface.co/google/flan-t5-small — Google FLAN-T5 small model card,
  declared Apache-2.0, revision 0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab. Pinned
  sizes and Git/LFS hashes: content/advisory-model.lock.json. Downloaded locally
  November 15 with verified hashes. Standard CPU text reranking only; no photos,
  diagnostic interpretation or model training. Runtime model card retained with
  ignored artifacts. Attribute Google/FLAN-T5 and Chung et al., “Scaling
  Instruction-Finetuned Language Models” (https://arxiv.org/abs/2210.11416).
- https://open-meteo.com/en/terms — reviewed for optional forecast integration;
  actual weather access disabled until usage terms are confirmed. No live weather
  observation is claimed. Application references display source/timestamp when used.

Advice-card provenance and checking dates are in content/knowledge.json.
Human Bangla/agronomic review is pending; coding-assistant source checks do not
replace it. Frontend/font licences are retained in apps/web/public/licenses/.

## Current state — 2026-11-15

Datasets A and B are now manually acquired and extracted locally. The Phase 2
access history below remains historical. Current inventory, archive hashes,
provenance limitations and measured results: [Phase 3 report](PHASE3_FIELD_RESULTS.md)
and reports/phase3/summary.json. No new network download was performed.

- A: user-attested Version 1, DOI 10.17632/jttrv2w27r.1; original archive
  `data/raw/Tomato Leaf Disease Classification Dataset.zip`, observed 2026-11-15.
  Extracted to data/raw/jttrv2w27r-v1; 2,995 JPEGs, counts match publisher. Preserve
  Nure Alam Siddiki Rachin, Nasim Mahmud Likhon and Md Abdullah Hel Baki attribution.
- B: user-attested Version 1, DOI 10.17632/74zvtzx9pr.1; original archive
  `data/raw/A High-Resolution Image Dataset of Tomato.zip`, observed 2026-11-15.
  Nested TOMATO_LEAF_DATASET.rar retained; image extraction in
  data/raw/74zvtzx9pr-v1. 1,007 images, counts match publisher. Preserve Puja Bapari,
  Md Zinnahtur Rahman Zitu and Mst Ummehani attribution.
- Both declare CC BY 4.0 at their official landing URLs; no licence/DOI file was
  embedded. Actual download timestamp/file IDs and publisher-provided checksums
  are unavailable. Local hashes establish integrity of these acquisitions only.
- Original images, labels and archive bytes were not altered; only metadata,
  conservative groups and disjoint research manifests were derived. No images
  were redistributed into Git. All selected images carry the source/version,
  original folder label, hash and CC BY 4.0 link in manifests.
- No diagnostic release or complete training-data independence is established.

## Historical Phase 2 record

Metadata rechecked for Phase 2 on 2026-11-14; field files not inspected.
Record actual download date, checksums, author attribution and modifications on
acquisition. Licence tags do not establish image rights or annotation quality.

| Role | Version / DOI | URL | Declared licence | Status |
|---|---|---|---|---|
| Primary | 10.17632/jttrv2w27r.1 | https://data.mendeley.com/datasets/jttrv2w27r/1 | CC BY 4.0 | Now acquired; Phase 3 audit complete with exclusions |
| Independent candidate | 10.17632/74zvtzx9pr.1 | https://data.mendeley.com/datasets/74zvtzx9pr/1 | CC BY 4.0 | Now acquired; duplicate/label concerns; pretraining independence unknown |
| Optional binary check | 10.17632/rnbsw72zb5.1 | https://data.mendeley.com/datasets/rnbsw72zb5/1 | CC BY 4.0 | Binary only; preserve supplied split |
| Deferred | PlantDoc | https://github.com/pratikkayal/PlantDoc-Dataset | CC BY 4.0 | ResNet training overlap; scraped-photo provenance needs review |
| Deferred | PlantVillage | https://huggingface.co/datasets/mohanty/PlantVillage | CC BY-SA 3.0 | Laboratory images; grouped leaf splits required |

## Phase 2 acquisition record

All three landing pages remained readable through web retrieval. Each specifies
version 1 and CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
These are publisher-declared counts, not locally audited file counts:

| ID | Title and publication date | Attribution: contributors as listed | Declared classes/counts |
|---|---|---|---|
| jttrv2w27r | Tomato Leaf Disease Classification Dataset; 2025-04-07 | Nure Alam Siddiki Rachin; Nasim Mahmud Likhon; Md Abdullah Hel Baki | Bacterial Spot 117; Yellow Leaf Curl Virus 234; Early Blight 524; Healthy 380; Late Blight 112; Leaf Miner Flies 884; Magnesium Deficiency 744; total 2,995 |
| 74zvtzx9pr | A High-Resolution Image Dataset of Tomato (Solanum lycopersicum) Leaves for Multi-Class Disease Detection and Classification from Bangladesh; 2025-07-07 | Puja Bapari; Md Zinnahtur Rahman Zitu; Mst Ummehani | Disease-Free 287; Fusarium Wilt 28; Blight Leaf 53; Septoria Leaf Spot 91; Mosaic Virus 51; Bacterial Spot 74; Yellow Leaf 18; Shot Hole Disease 141; Leaf Curl 264; total 1,007 |
| rnbsw72zb5 | Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment; 2024-08-28 | Mangsura Kabir Oni; Tabia Tanzin Prama | Healthy/H 486; Diseased/D 546; total 1,028; corresponding region-annotation text files; published train 868 and validation 160 (80 healthy, 80 diseased) |

A reports Bangladesh captures on March 10–20, 2025. B reports natural fields in
Nazirpur, Pirojpur, with leaf-focused cropping; cropping is preprocessing even
though its description also calls the images raw. C reports complex backgrounds
and region annotations. Actual annotation schema, folder names, formats, capture
groups, expertise, duplicates and image-level label validity remain unverified.

### Access outcome

The official API documentation is https://data.mendeley.com/api/docs/. Its indexed
documentation identifies `https://api.data.mendeley.com` as the current host,
and documents these read endpoints (not requests executed during this phase):

- `GET /datasets/{id}?version=1`: public dataset metadata.
- `GET /datasets/{id}/files?version=1`: file metadata, with documented pagination.
- `GET /datasets/{id}/zip?version=1`: archive metadata including size/hash/status.

The docs describe OAuth2/OIDC; anonymous access must not be assumed. No token was
obtained or used. Direct GET of the documentation page outside the network
sandbox returned **403 Forbidden**. Automated Mendeley access stopped at that
response, as requested. The current API's dataset/file endpoints were **not
tested**; the docs-page failure does not prove the current API is inaccessible.
Earlier Phase 1 403 responses came from a different, previously attempted
website file-list endpoint; do not present them as current-host API results.

**Verified filenames, file IDs, per-file/archive sizes, checksums and download
URLs: unavailable for A, B and C.** No archive/image was downloaded; no acquisition
date can be recorded. Do not invent filenames or approve an unknown-size transfer.
The structured request log is `reports/phase2_access.json`; browser instructions
are in `docs/PHASE2_FIELD_VALIDATION.md`.

Each eventual acquisition record must retain dataset DOI/version, file ID/name,
official source URL, declared and actual byte size/hash, actual download date,
licence/attribution and local acquisition-group ID. Keep original archives and
labels unchanged in ignored data/raw/. Preserve C's provided split. No candidate
has demonstrated independence from either model's training photographs.

Model IDs, revisions, class ordering, declared licences and preprocessing are
in ml/models.lock.json. The downloader verifies the pinned Hub tree's weight
SHA-256 and configuration Git blob hashes, then records SHA-256 values for all
files in ignored models/checkpoints/artifacts.json. This is an integrity receipt,
not an upstream-rights certificate. Never modify it to bless altered artifacts.

Attribution must include original authors, dataset title, DOI/version, licence
link and modifications. Preserve ConvNeXt's requested credit: “Multi-crop disease
models, IXR (agritechixr)” and the training datasets. Detailed LeafNet/private-photo
overlap remains unverified. ResNet metadata identifies PlantVillage/Cropped-PlantDoc.
No model-card score is a measured Foshol Sathi score.

## Phase 6 source and weather status

2026-11-15: retained exact short source passages in canonical knowledge records, including BAMIS excess-rain drainage guidance. Human review remains pending. Open-Meteo terms were rechecked: competition promotional-use permission remains unresolved, so live requests remain disabled. No Phase 6 live forecast is claimed. Current implementation and reproducible checks: docs/PHASE6_DELIVERY.md and reports/phase6/. Historical Phase 3/4 artifacts were preserved.

## Phase 7 current sources

MET Norway Locationforecast 2.0: human terms acceptance and legitimate application contact supplied; live forecasts verified for Dhaka/Rajshahi. Terms, licence, exact verified coordinates and minimal Minnesota tomato soil-moisture source scope are documented in docs/PHASE7_DELIVERY.md. Human agricultural review remains pending. Phase 6 weather status above is historical.

## Phase 8 assistant evidence

2026-11-15: BAMIS tomato and Minnesota tomato source sections re-read for narrowly paraphrased soil testing, season dependence, transplanting and careful harvest records. Full locators, applicability and pending review are in content/knowledge.json assistant_records and docs/PHASE8_DELIVERY.md. FAO candidate URL returned 404 and was excluded. No new API/model/dataset rights are assumed.


## Phase 8.5 — crop, calendar and district expansion (2026-11-15)

- BAMIS / DAE Aman: https://www.bamis.gov.bd/crops/view/74 — water requirements
  vary with variety, soil, season and climate; heading/flowering sensitivity.
  The Aman-labelled page includes broader rice information. Only the narrow water
  precautions are used for selected Aman; no Aus/Boro schedule or numerical water
  prescription is transferred. Three canonical records; human review pending.
- BAMIS / DAE potato: https://www.bamis.gov.bd/crops/view/52 — moisture,
  wet/dry variation and temperature context. Four short original Bangla precaution
  records. Numeric thresholds, fertiliser and chemical schedules are excluded.
- BAMIS regional crop calendars:
  https://www.bamis.gov.bd/calendar/1/13/9/ (Rabi tomato),
  https://www.bamis.gov.bd/calendar/1/74/9/ (Aman),
  https://www.bamis.gov.bd/calendar/1/52/9/ (potato).
  Linked official PDFs and checking method are in docs/PHASE85_DELIVERY.md.
  Stage names and general seasonal spans retain Dhaka-region applicability.
  No images/full calendars are copied. Open redistribution rights were not
  established: only selected factual summaries, original paraphrases and links
  are used; no ownership or blanket licence claim is made.
- District registry: https://github.com/nuhil/bangladesh-geocode,
  districts/districts.json, publisher MIT, Copyright (c) 2014 Nuhil Mehdy.
  Full licence in content/locations-LICENSE.txt; acquisition hash/provenance in
  content/locations.json. Publisher describes DC-office points from mixed
  government/Wikipedia/Google Maps inputs; upstream rights and claimed positional
  accuracy are not independently certified. Do not repeat the publisher's accuracy
  claim as measured fact. Dhaka/Rajshahi retain Phase 7 GeoNames city points.
  All 64 rows were checked for unique IDs, finite coordinates and Bangladesh bounds;
  this is structural validation, not a district-boundary survey. Forecast points
  are approximate, not district centroids or farmer coordinates.
- MET terms, operator acceptance, real-contact identification, CC BY 4.0 credit,
  cache intervals and request limits remain from Phase 7. Actual forecast coverage
  checks for Dhaka/Rajshahi/Sylhet are in reports/phase85/verification.json.
- The BRRI water PDF candidate could not be retrieved and was not used. NASA POWER
  climatology was deferred; no historical climate dataset or prediction is claimed.


## Phase 8.5 corrective patch — potato standing water

Verified the official University of Minnesota Extension potato publication:
https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-potatoes
(“Planting and growing → Soil testing and fertilizing”, well-drained soil paragraph).
The new `umn-potato-drainage` source and `potato-waterlogging` record use only a
short original Bangla precaution to check drainage if water is actually standing.
This does not transfer Minnesota dates, water amounts, fertiliser or disease advice.
No source photos/full article are copied. Referral remains a safety template;
human agricultural/Bangla review is pending. The UF/IFAS candidate could not be
read because of redirect loops and was not added. BAMIS snippets mixing crops were
not treated as potato-specific drainage evidence. Corrective verification is
isolated in reports/phase85-corrective/; prior evidence remains unchanged.


## Phase 8.6 — bounded research transfer learning

The original A/B dataset versions, authors, DOI and publisher-declared CC BY 4.0
remain as registered above. A's official v1 page and CC BY 4.0 were re-read for
this phase; B's page timed out, so its licence/provenance relies on the prior
verified register, not a new successful page read. No datasets were downloaded
or redistributed, and original ZIP hashes match Phase 3.

Reused `neghani/plantvillage-resnet18` at the existing pinned revision with its
previously registered Apache-2.0 declaration. The model card could not be re-read
in this tool session; all existing config/weight hashes were checked by the
original strict adapter. Only a new 3,591-parameter head was trained, privately
stored with hash receipt. No original checkpoint was modified. Existing ResNet
and historical ConvNeXt baselines retain their original provenance limitations.

Three Wikimedia non-leaf thumbnails were attempted through verified official
links and returned HTTP 403; no alternate route/restriction bypass was attempted.
Instead, three already installed Ubuntu wallpapers provided small non-leaf controls:
Clouds — Tibor Mokánszki; Northan lights — Hajime Mizuno; Fuwafuwa nanbatto san
(dark) — João Amaral. Author/CC BY-SA 4.0 coverage was checked in
/usr/share/doc/ubuntu-wallpapers-noble/copyright, whose SHA-256 is retained in
reports/phase86/control_sources.json. Upstream source:
https://launchpad.net/ubuntu-wallpapers ; licence:
https://creativecommons.org/licenses/by-sa/4.0/ . Two are photographs, one is an
illustration. Local copies were resized to <=960 pixels and JPEG-reencoded;
credits/licence/modifications are retained. Images remain ignored and are not
redistributed through Git. These are obvious controls, not Bangladesh field
photos or representative other-crop/OOD validation.

The new model failed its deployment gate. Neither source folder labels nor local
training establish validated symptom labels, diagnosis or agricultural efficacy.
Full results, scope and control-access history: docs/PHASE86_DELIVERY.md and
reports/phase86/. No reserved field image was inferred or used to tune thresholds.

## Phase 9.1 — homepage photography and design methodology

- Hero: Ashraful Haque Akash, farmer planting rice, publisher location Araihazar,
  Narayanganj, Bangladesh:
  https://unsplash.com/photos/man-in-blue-t-shirt-planting-rice-on-fields-MuiC_cZL80Q .
- Secondary landscape: Tulsie Chandra Barman, Bangladesh rice fields; publisher
  location Depression Road, PSTU:
  https://unsplash.com/photos/vast-green-rice-fields-under-a-clear-sky-9on4UaUc4i8 .
- Both source pages and https://unsplash.com/license were checked. The standard
  Unsplash License permits downloaded use/modification, including commercially,
  subject to its restrictions. No Unsplash+ content or API integration. Local WebP
  derivatives have resize/crop/compression only, with author/source credits and
  licence links in apps/web/public/licenses/PHOTOGRAPHY.txt. Download/derivative
  hashes and dimensions: apps/web/src/assets/photography.json. Publisher geography
  is not independent field verification or evidence of any rice growing season.
  Photos are illustrations, not product endorsements or farmer-outcome evidence.
- A Pexels source download returned HTTP 403 and was abandoned. No Pexels asset
  is included. No generative image asset or fabricated agricultural scene is used.
- Design reference https://innovation.brac.net/fif/innovationchallenge/ was viewed
  for editorial quality only. No site images, branding, dates or copy were reused.
- Method: Unslop by Damir Sokolovsky (@heydamir), CC BY 4.0:
  https://heydamir.design/unslop . Attribution retained in delivery documentation,
  the shared stylesheet and public credits. See docs/PHASE91_DELIVERY.md.

## Phase 9.1B — agricultural references and licensed photographs

Canonical evidence and locators: `content/health_guidance.json`,
`content/regional_calendars.json`, `content/disease_library.json`.
Full inventory, coverage and exact source links: `docs/PHASE91B_DELIVERY.md`.

- BAMIS official crop catalogue pages for potato (52), tomato (13) and Aman (74)
  were read. Five PDF headers/month/stage rows were extracted: potato Dhaka
  `2019/11/14/8853.pdf`, Aman Dhaka `2019/08/04/4333.pdf`, Aman Rangpur
  `2019/08/04/4323.pdf`, tomato Dhaka `2023/03/16/26455.pdf`, tomato Rajshahi
  `2023/03/16/26465.pdf`, all under `https://www.bamis.gov.bd/res/public/calendars/`.
  District lists are crop/document-specific; tomato includes Kishoreganj in Dhaka,
  unlike the reviewed potato/Aman documents. Summary facts and source links only;
  no blanket redistribution licence or full PDF/image republication is assumed.
- UMN, UConn, Maryland Extension and UC IPM sources provide narrow descriptions
  and precautions. RRDI/Sri Lanka Department of Agriculture provides brown-spot,
  false-smut and holistic observation descriptions. Existing BAMIS water guidance
  is preserved. Original short Bangla paraphrases exclude chemical/nutrient doses,
  foreign planting dates and unverified diagnosis. Referral is a safety template.
- IRRI's disease index was readable, but linked Drive chapters were not available
  as readable text; no unread chapter advice was used. BRRI disease catalogue and
  indexed false-smut publication titles verify terminology only. The BRRI brown
  spot training PDF returned an access challenge and was excluded as substantive
  evidence. Some BRRI direct pages failed; indexed title verification is not a
  claim of reading their full management publications.
- Nine Commons original photographs, three per crop, have source crop/disease
  captions, author and CC BY 3.0/3.0 US, CC BY-SA 3.0 or CC0 declarations checked.
  Resize/WebP derivatives retain original licence and required attribution.
  Rice photographs do not establish Aman-specific variety or seasonal validation.
  New calendar-panel image: © কুউ পুলক, Munshiganj potato field, CC BY-SA 4.0:
  https://commons.wikimedia.org/wiki/File:Potato_field_bd.jpg .
  Public credit/licence inventory: `apps/web/public/licenses/DISEASE-IMAGES.txt`.
  Original download links/hashes and derivative dimensions/hashes are recorded
  in `reports/phase91b/image-acquisition.json` and `image-derivatives.json`.
- One download returned 429; acquisition paused and later resumed slowly with
  stop-on-429 handling. All included assets were successfully downloaded and
  visually inspected. No AI-generated or training/holdout images were used.
  No agricultural expert approval, photo endorsement or farmer benefit is claimed.

## Phase 9.1C — distinct full-width hero photograph

Ibrahim Husain Meraj, “Clear sky with paddy field in Bangladesh Agricultural
University, Mymensingh”, publisher date 8 August 2014:
https://commons.wikimedia.org/wiki/File:Clear_sky_with_paddy_field_in_Bangladesh_Agricultural_University,_Mymensingh.JPG .
Original author/caption and CC BY-SA 4.0 checked on the file page:
https://creativecommons.org/licenses/by-sa/4.0/ . Original download: 3,258,025 bytes.
Local 640/1280/1920 WebP derivatives retain this licence; resize/compression and
CSS display crops only. No generated edits. Exact download/hash/dimension receipt:
`reports/phase91c/hero-provenance.json`; public attribution in `/licenses/HERO.txt`
and the photography credit file. The photograph is illustrative, not current
weather, a measured outcome or a farmer endorsement. Existing feature photos and
all agricultural sources remain unchanged. See `docs/PHASE91C_DELIVERY.md`.
### Phase 9.1D homepage photography

- Hero: Hasib Dinar, [Green Trees and Meadow](https://www.pexels.com/photo/green-trees-and-meadow-16408959/), publisher location Dhaka, Bangladesh; [Pexels licence](https://www.pexels.com/license/).
- Health panel: Salauddin.hossain, [Farmer is picking up the tares from paddy field](https://commons.wikimedia.org/wiki/File:Farmer_is_picking_up_the_tares_from_paddy_field.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Calendar panel: Balaram Mahalder, [Farmer of Bangladesh](https://commons.wikimedia.org/wiki/File:Farmer_of_Bangladesh.jpg), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

Original pages/licences were inspected during this milestone. Resized/compressed
WebP derivatives and responsive crops; no generated editing or watermark removal.
Complete current homepage attribution is accessible through the footer link at
`/licenses/PHOTOGRAPHY.txt`; scientific-library image/source credits remain visible.
Hashes, download URLs, dimensions and sizes: `reports/phase91d/photography.json`.
These illustrate agriculture; no pictured farmer is claimed as a user or endorser.
