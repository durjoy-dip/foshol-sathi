# Phase 9.1B — agricultural features and visual references

## Implemented scope and original defects

The old crop-health view reused `/api/v1/analyze`, fetched district weather and
returned climate precautions. District therefore affected weather context, but
was not a symptom assessment input. Growth stage only influenced the general
advisory retrieval. The calendar showed Dhaka metadata for every selected district.

The new health workflow deliberately separates manual observation precautions
from weather. **District is removed from crop health.** Crop, meaningful growth
stage and visible observations remain. The shared climate/assistant district and
stage selections, combobox and weather pipeline are preserved.

- Dedicated deterministic health endpoints return crop/stage-compatible options
  and source-linked observations, precautions and escalation guidance.
- Clickable checkbox labels have visible selected states and checkmarks. Multiple
  observations are supported; “ঠিক বুঝতে পারছি না” is mutually exclusive.
- Empty, duplicate, cross-crop, wrong-stage and unknown selections are rejected.
- Stage is hidden for tomato because its implemented precautions do not vary by
  stage. The health request explicitly uses unknown stage for tomato rather than
  silently relying on the shared climate stage. For Aman/potato it filters
  grain/tuber observations; Aman flowering has a specific
  source-backed water-deficiency caution. Unknown stage remains available.
- Responses describe observations without asserting infection, nutrient deficiency
  or a diagnosis. No pesticides, chemical dosages or irrigation schedules.
- Regional calendar lookup uses explicit crop-specific district lists from five
  official PDFs. Unverified combinations show an unsupported state and official
  discovery link, with **no Dhaka fallback**.
- New educational library: nine authentic, attributed reference photographs,
  three per crop. No upload, image matching, classifier or diagnosis.
- Five-feature navigation and photographic homepage directory retain climate care
  as primary. The existing fixed header measures its height after wrapping.

New implementation: `services/api/field_reference.py`, `content/health_guidance.json`,
`content/regional_calendars.json`, `content/disease_library.json`,
`apps/web/src/DiseaseLibrary.tsx`; updated Supporting, FarmContext, shell and
homepage components. Three additive API paths are documented in OpenAPI and
regenerated TypeScript types. Existing path/schema definitions are unchanged;
receipt: `reports/phase91b/api-compatibility.json`.

## Crop-health coverage

| Crop | Supported observations | Stage restrictions |
| --- | --- | --- |
| Tomato | Unsure, standing water, leaf spots, curling, yellowing, wilting | No stage field: general precautions; no disease prediction |
| Aman rice | Unsure, field water, brown leaf spots, yellow/drying leaves, grain-ball-like changes | Grain-ball option only unknown, grain formation or harvest; flowering water caution |
| Potato | Unsure, standing water, leaf spots, curling, rough marks on harvested tubers | Harvested-tuber option only unknown or harvest |

There are **16 crop-specific records**. Every option is exercised against every
applicable registry stage in structural tests, with source linkage checked.
This does not establish agricultural effectiveness or expert validation.
Rice guidance does not transfer tomato drainage assumptions: standing water can
be appropriate for rice; farmers are not told to drain rice fields automatically.

## Agricultural sources and usage

Records contain crop/stage applicability, original Bangla descriptions/actions,
source IDs, evidence locators, source URLs, review status and escalation templates.
Source text and images are treated separately: no publisher photograph is copied
merely because its agricultural article is readable.

- BAMIS / DAE: [tomato](https://www.bamis.gov.bd/crops/view/13),
  [Aman](https://www.bamis.gov.bd/crops/view/74),
  [potato](https://www.bamis.gov.bd/crops/view/52) and official calendar PDFs below.
  Existing water precautions retain their narrow crop-specific scope.
- [UMN early blight](https://extension.umn.edu/disease-management/early-blight-tomato-and-potato),
  [late blight](https://extension.umn.edu/disease-management/late-blight),
  [potato care/scab](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-potatoes),
  [UConn Septoria](https://ipm.cahnr.uconn.edu/tomato-septoria/),
  [UC IPM potato leafroll](https://ipm.ucanr.edu/agriculture/potato/leafroll/),
  [Maryland tomato precautions](https://extension.umd.edu/resource/bacterial-diseases-tomato).
  Only observable signs and narrow cultural precautions; foreign seasonal,
  chemical, varietal and numerical prescriptions are excluded.
- Sri Lanka government RRDI: [brown spot](https://doa.gov.lk/rrdi_ricediseases_brownspot/),
  [false smut](https://doa.gov.lk/rrdi_ricediseases_flashsmut/) and
  [holistic observation](https://doa.gov.lk/rrdi_ricediseases_diagnose_plantsymptoms/).
- [IRRI disease index](https://rice-diseases.irri.org/contents) was read for taxonomy
  and source discovery. Linked Drive chapters did not expose readable contents in
  the web tool; their unread text is not used as symptom evidence.
- [BRRI disease catalogue](https://riceprofile.brri.gov.bd/index.php/cultivation/disease)
  verifies Bengali disease terminology. BRRI's false-smut publication title was
  visible in indexed official results; direct news/publication pages failed.
  Only that title/name is used, not unread treatment content. A brown-spot training
  PDF returned an access challenge and was excluded as substantive evidence.
- [Government of India bacterial-blight warning](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2305956&lang=2&reg=48)
  supports observation of yellowing/marginal drying; it is not used to diagnose.

Bangla actions are concise original paraphrases, not full article republications
or claims of a blanket government-content licence. Review by a Bangladeshi
agricultural professional and Bangla usability review are still pending.

## Verified calendar inventory

| Crop | Actual region | Explicit district IDs | Document and seasonal span |
| --- | --- | --- | --- |
| Potato | Dhaka | dhaka, tangail, gazipur, munshiganj, manikganj, narayanganj, narsingdi | [2019 PDF, p1](https://www.bamis.gov.bd/res/public/calendars/2019/11/14/8853.pdf), October–January |
| Aman | Dhaka | same seven as potato | [2019 PDF, p1](https://www.bamis.gov.bd/res/public/calendars/2019/08/04/4333.pdf), June–November |
| Aman | Rangpur | rangpur, kurigram, gaibandha, lalmonirhat, nilphamari | [2019 PDF, p1](https://www.bamis.gov.bd/res/public/calendars/2019/08/04/4323.pdf), June–October |
| Tomato | Dhaka | Dhaka seven plus kishoreganj | [2023 PDF, p1](https://www.bamis.gov.bd/res/public/calendars/2023/03/16/26455.pdf), Rabi September–February |
| Tomato | Rajshahi | rajshahi, chapainababganj, naogaon, natore | [2023 PDF, p1](https://www.bamis.gov.bd/res/public/calendars/2023/03/16/26465.pdf), Rabi November–April |

Crop-specific coverage: **tomato 12 districts, Aman 12, potato 7**. Other district/crop
combinations are unsupported in this extraction. This is a coherent partial
regional calendar, not nationwide coverage. Other official calendars exist on the
three BAMIS catalogue pages; they are not presumed verified by this milestone.
The tomato PDFs also contain other-season material; the implemented entries are
explicitly **Rabi only**. Aman is not Aus/Boro.

Headers supply district lists; month and stage rows supply the summaries.
The newer Dhaka tomato document includes Kishoreganj, which is absent from the
reviewed older potato/Aman documents. Administrative divisions are not substituted
for agricultural regions. Displayed spans cover the whole calendar; stage names
are ordered, without invented per-stage planting/harvest dates. Historical normal
weather figures in these PDFs are not shown as live forecasts or new risk scores.

## Educational image inventory and permission

| Crop | Disease example | Photographer / licensor | Licence |
| --- | --- | --- | --- |
| Rice, shown under Aman | Brown spot | Donald Groth, LSU AgCenter, Bugwood.org | CC BY 3.0 US |
| Rice, shown under Aman | Bacterial leaf blight | Donald Groth, LSU AgCenter, Bugwood.org | CC BY 3.0 US |
| Rice, shown under Aman | False smut | Aciculo | CC BY-SA 3.0 |
| Potato | Common scab | Clemson University–USDA Cooperative Extension Slide Series, Bugwood.org | CC BY 3.0 US |
| Potato | Leafroll | William M. Brown Jr., Bugwood.org | CC BY 3.0 |
| Potato | Late blight | Howard F. Schwartz, Colorado State University, Bugwood.org | CC BY 3.0 US |
| Tomato | Early blight | Clemson University–USDA Cooperative Extension Slide Series, Bugwood.org | CC BY 3.0 US |
| Tomato | Late blight | Scot Nelson | CC0 |
| Tomato | Septoria leaf spot | Wolan268 | CC0 |

Exact original file pages, download URLs, crop/disease captions, authors, licences,
original/derivative hashes and dimensions are recorded in the library JSON and
`reports/phase91b/image-acquisition.json`. Public credits:
`apps/web/public/licenses/DISEASE-IMAGES.txt`, linked beside photographs and from
the feature directory/library. Image identity is supported by the original source
caption and agricultural description; this is not a new laboratory diagnosis.
Rice images are general rice references, not proven Aman-variety/season images.

The calendar panel additionally uses © কুউ পুলক's
[Munshiganj potato field](https://commons.wikimedia.org/wiki/File:Potato_field_bd.jpg),
CC BY-SA 4.0. Existing licensed Bangladesh rice-field and farmer photographs serve
the weather and assistant panels. Crop health and reference panels use explicitly
labelled reference photographs, not photographs of the user's crop.

Only resize/WebP compression and responsive display crops are used. No generated
disease imagery, recoloring or hotlinks. Reference details display the full image
with its source caption context. Share-alike derivatives retain the same licence;
application code is not relicensed. New WebP assets and small panel variants total
**901,996 bytes**, with lazy loading and intrinsic dimensions. The directory uses
responsive image variants; this is not a measured slow-network performance score.

One image download returned HTTP 429. Acquisition paused, then resumed sequentially
with 15-second spacing and stop-on-429 handling. The remaining verified originals
downloaded successfully. No access restriction was bypassed. Original photographs
are not from training datasets or the reserved evaluation set.

## Design review and verification

Unslop polish mode retained the product direction: grounded, warm and direct;
field photography and readable agricultural bulletins. Climate remains the large
primary panel; four supporting photographic sections use quiet rules and the
existing forest/lime/ivory system. No gradients, dashboards or invented statistics.
Method credit: Unslop by Damir Sokolovsky (@heydamir), CC BY 4.0,
https://heydamir.design/unslop . Installed skill:
`/home/spidey/.codex/skills/unslop/SKILL.md`.

- Existing baseline: 282 Python tests passed before changes.
- Updated Python suite: **493 passed**, including all exposed observation/stage
  combinations, 192 district/crop calendar lookups, source linkage and image hashes.
- Full browser suite: **109 passed across 17 fresh-process groups**. Targeted
  final correction checks repeat 22 cases; they are not added to the unique total.
- New browser cases cover all three health workflows, multi-selection, stage
  exclusions, crop switches, all five calendar entries, unsupported districts,
  all nine images/alt text and five-feature navigation across requested widths.
- Existing regression suite includes Phase 9.1A Bengali/IME/Enter selection,
  result persistence/races, fixed header, assistant follow-ups, climate workflow,
  labelled AI/fallback and image-classifier exclusion.
- Production build, TypeScript checking, Ruff and whitespace checks are run.
  There is no installed separate ESLint/unit-test frontend framework.
- Final measured browser counts and receipts are in `reports/phase91b/verification.json`
  and `browser.json`. Fixtures remain labelled; tests do not establish agronomic
  correctness, human review, real-device IME behavior or farmer outcomes.

Saved previews: [desktop homepage](../reports/phase91b/homepage-desktop.png),
[mobile homepage](../reports/phase91b/homepage-mobile.png),
[mobile reference library](../reports/phase91b/library-mobile.png).
`preserved-evidence.json` verifies all 130 pre-existing files in the protected
snapshot are unchanged, including weather code, historical reports, manifests and
the existing knowledge/location registries. New content lives in separate files.

During verification, a new synchronous TestClient test hung in this environment;
it was replaced with the project's asynchronous ASGI transport approach. An API
snapshot test initially failed because the three additive routes were not yet
documented; OpenAPI/types were regenerated after verifying that every existing
path and schema component remained identical. Initial browser draft tests used
a timeout-based alternate label lookup; these were corrected to choose the known
crop-specific label directly. No safety assertion was removed to obtain a pass.
A targeted check was also started while Vite was replacing build files; its first
page received the explicit “Build apps/web first” response. Build and browser
verification were then run sequentially.

## Local run and manual verification

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8770 --no-access-log
```

Open http://127.0.0.1:8770 . Port 8768 was occupied during verification and its
existing process was left untouched. Use one worker and existing private `.env`.

1. Open crop health without selecting any district. Choose each crop, and a stage
   where the field is available (Aman/potato; tomato omits it);
   select two visible symptoms, check the selected states, then press সতর্কতা দেখুন.
   Read observation, precaution, escalation and individual source links.
2. For potato, harvested-tuber marks disappear at seedling stage. For Aman,
   grain-ball observations disappear at seedling/vegetative/flowering and reappear
   at grain/harvest or unknown stage. Crop switches clear previous observations.
3. Open calendar: Dhaka works for all three crops; Rajshahi tomato and Rangpur
   Aman display their actual region/period. Kishoreganj tomato works, while its
   potato/Aman combination is unsupported. Feni must never silently show Dhaka.
4. Open the disease examples. Switch all three crops; inspect three images each,
   English/Bangla names, source/licence links and uncertainty. No upload appears.
5. Check all five header links, mobile wrapping, keyboard focus and no overflow
   at 360, 390, 768, 1024, 1280, 1440 and 1920px. Check lazy images after scrolling.
6. Repeat the Phase 9.1A district Enter/IME and retained-weather-result checks.
   Disconnect networking: API errors/retry are explicit, not invented advice.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/phase91b
# Stop only your own server on 8770 first:
rtk proxy .venv/bin/python reports/phase91b/run_browser.py
```

Remaining limitations: partial calendar coverage, preliminary original Bangla
paraphrases, human agronomy/accessibility/farmer testing pending, image identity
dependent on attributed source captions, and no diagnostic capability. Prior
weather availability limitations remain; this milestone does not claim a fresh
64/64 live weather verification. Weather cache/provider code is unchanged.
All historical evidence, models, datasets and reserved images remain untouched.
No commits, pushes, purchases, deployment or Phase 10 work.
