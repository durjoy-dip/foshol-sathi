# Phase 9.1C — homepage, navigation and agricultural workflow refinement

## Implementation and root causes

This milestone changes frontend presentation and navigation. Backend handlers,
MET Norway proxy/cache, agricultural records, regional mapping, model safeguards
and API contracts are preserved.

The previous homepage owned the weather form and results, which made home and
weather navigation indistinguishable. Crop-health field counts varied by crop;
variable content length also toggled the browser scrollbar without reserving
space. Calendar exposed all 64 districts even though its verified coverage is
partial. Those are corrected as follows:

- **Navigation:** fixed forest header; lime branding; reserved 1px borders on all
  links and a lime rectangular border on the active feature. No weight/size change
  on selection, no pill shape. Desktop (1280px and wider) is 72px high. Tablet
  widths use a 128px two-row header; narrow mobile uses 236px for five visible,
  touch-sized links. ResizeObserver continues to measure the actual header for
  page padding and anchor offsets. Home has no falsely selected feature.
- **Homepage:** one full-width authentic Bangladesh landscape, accessible HTML
  headline/body on the left, then five photographic feature panels and footer.
  The old hero action, split hero, repeated hero farmer and homepage form/intro
  are removed. The farmer photograph remains only on the assistant feature panel.
  A localized flat forest text backing preserves readability without darkening
  the entire photograph or using gradients.
- **Dedicated weather page:** the existing form/results run at `/#/weather`.
  Navbar and weather panel both reach it. Brand links return to `/`. Existing
  state, submitted-result context, loading/errors, request tokens/cancellation,
  district search, crop/stage context, citations and retained results remain.
- **Panels:** the weather panel stays primary; four supporting forest panels use
  two desktop columns and one mobile column. All use readable light text, lime
  directional icons and compact bottom-left photo credits/location context.
- **Health:** every crop starts with crop and symptoms only. Local contextual
  stage is separate from the climate form's stage. Aman standing-water and
  stage-scoped grain/tuber observations ask for stage only when selected. Unknown
  must be explicitly chosen; it produces general conditional guidance. Incompatible
  stage/observation combinations block submission with an explanation instead of
  silently dropping the observation. Backend validation remains unchanged.
- **Health results:** “আপনার করণীয় ও সতর্কতা”, one preliminary/non-diagnostic
  disclosure, observation/action/source sections, and deduplicated escalation
  guidance. Original source-backed precaution strings are unchanged.
- **Alignment:** visible vertical scrolling and `scrollbar-gutter: stable`
  reserve space; crop switches do not change the main container's x/width.
- **Calendar:** crop first, district second. The combobox uses only the current
  crop's verified district IDs from the existing canonical JSON. A supported
  selection is retained on crop change; an incompatible one is cleared, never
  substituted. The helper explains calendar coverage rather than forecasts.
  District/region and crop are prominent; a restrained tinted “পঞ্জিকার সময়কাল”
  panel highlights the full regional seasonal span. It does not assign exact
  activity dates. A result-context guard prevents an old crop/district response
  from being rendered under newly edited context.

Main files: `apps/web/src/{ApplicationShell,HomeSections,Supporting,FarmContext,main}.tsx`
and `identity.css`. Back links in Assistant and DiseaseLibrary point to weather.
No dependencies, frameworks, backend endpoints or new agricultural claims.

## Routes and compatibility

| Destination | Hash route |
| --- | --- |
| Homepage | `/` or `/#` |
| Weather and crop care | `/#/weather` |
| Assistant | `/#/assistant` |
| Crop health | `/#/health` |
| Calendar | `/#/calendar` |
| Educational references | `/#/reference` |

Hash routes work with the existing FastAPI static serving; no server-side router
or paid hosting change. Direct access and reload render the requested feature.
Browser history is retained. Legacy `/#care` opens/focuses the weather form;
weather result `#source-*` links keep the weather view and target its source.
Refreshing a source link cannot restore an unpersisted prior result; photographs
and private conversations are not persisted by this work.

## Hero provenance and image handling

New source: [Clear sky with paddy field in Bangladesh Agricultural University,
Mymensingh](https://commons.wikimedia.org/wiki/File:Clear_sky_with_paddy_field_in_Bangladesh_Agricultural_University,_Mymensingh.JPG),
by **Ibrahim Husain Meraj**, publisher-described photograph dated 8 August 2014.
Licence: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
It is an illustrative agricultural landscape, not today's weather or proof of
climate resilience outcomes. Location is the publisher's attribution, not a new
survey. Original size was 3,258,025 bytes. Resized/compressed locally:

| Variant | Size |
| --- | --- |
| 640 × 480 WebP | 24,836 bytes |
| 1280 × 960 WebP | 69,816 bytes |
| 1920 × 1440 WebP | 132,842 bytes |

`reports/phase91c/hero-provenance.json` records source/download links, hashes,
dimensions, attribution and modifications. Public credits are in
`apps/web/public/licenses/HERO.txt` and the existing photography credit file,
with links on the hero itself. Derivatives retain CC BY-SA 4.0. No generated
imagery, recoloring or hotlinks. CSS provides responsive focal crops; the source
photograph is not cropped destructively. Hero priority is high; feature photos
remain lazy and use existing responsive variants. No hero/panel photograph is
duplicated. Existing feature source/licence references remain accessible.

## Unslop review

Installed skill: `/home/spidey/.codex/skills/unslop/SKILL.md`.
Method credit: Unslop by Damir Sokolovsky (@heydamir), CC BY 4.0,
https://heydamir.design/unslop . User explicitly requested implementation of this
direction, so no additional direction confirmation was required.

Product: contextual crop care for Bangladeshi farmers. Character: grounded, warm,
direct. World: open fields and agricultural bulletins. Moments: one landscape and
real crop-care content. Signature: quiet field-edge rules and lime active border.
The previous restrained visual identity was preserved; this is a focused polish
and requested structure change, not a new visual system. Passes address spacing,
forest/light contrast, existing line icons, concise Bangla, the existing Noto Sans
Bengali typeface, route/layout hierarchy, focus/selected states, authentic imagery
and restrained/reduced motion. No gradients, fake metrics, decorative badges,
testimonials or generated diagnosis claims.

Before images are the preserved, verified Phase 9.1B homepage captures copied to
this milestone, not freshly invented mockups. Actual updated browser captures are
saved separately with the verification receipt. They show the desktop/mobile
homepage and representative agricultural views.

| View | Before | After |
| --- | --- | --- |
| Desktop homepage | [Phase 9.1B capture](../reports/phase91c/before-desktop.png) | [1440px](../reports/phase91c/after-desktop.png) |
| Mobile homepage | [Phase 9.1B capture](../reports/phase91c/before-mobile.png) | [390px](../reports/phase91c/after-mobile.png) |

Additional actual previews: [weather desktop](../reports/phase91c/weather-1440.png),
[weather mobile](../reports/phase91c/weather-390.png),
[health result desktop](../reports/phase91c/health-result-1440.png),
[health result mobile](../reports/phase91c/health-result-390.png),
[calendar desktop](../reports/phase91c/calendar-1440.png),
[calendar mobile](../reports/phase91c/calendar-390.png).
The final rendered review found readable photograph credits, stable container
alignment, correctly offset feature headings and readable guidance hierarchy.

## Verification

Evidence lives only under `reports/phase91c/`; historical report runners were not
rerun. Baseline Python suite: **493 passed**. Final results are recorded in
`verification.json` and `browser.json`, with individual browser group logs.

Coverage includes:

- All existing Python tests; TypeScript/Vite production build; Ruff and whitespace.
- Existing climate requests, real local text reranking, labelled fallback,
  assistant follow-ups, unsupported questions, no-classifier behavior and sources.
- Phase 9.1A Bengali/English district matching, all 64 climate district selections,
  IME/Enter guards, retained weather result context, failures and late-response races.
- Updated route expectations after the intentional homepage split. Each feature,
  logo/home, browser back/forward, reload and legacy form anchor.
- All supported crops, crop-specific health options, multi-selection, contextual
  stage questions, unknown-stage acknowledgement and incompatible-stage blocking.
- Every calendar-supported district selection (12 tomato, 12 Aman, 7 potato),
  crop-specific clearing/retention, excluded district search and official sources.
- Images load with alt text, distinct hero/panels, fixed header offsets, stable
  health-container alignment and no horizontal overflow at **360, 390, 768,
  1024, 1280, 1440 and 1920px**, desktop and mobile Chromium emulation.

An initial test-only JSON import required the Node filesystem loader rather than
a bare JSON import. Another assertion incorrectly counted the crop select's native
options instead of scoping to the district listbox; it was corrected. These draft
failures remain in the initial targeted-run evidence; final regression receipts
distinguish final results. No production safeguard was weakened.

Final completed checks:

| Check | Actual result |
| --- | --- |
| Python regression suite | **493 passed**, 6.91 seconds; baseline 493 passed |
| Full browser regression suite | **127 passed**, 19 groups, no failed groups |
| Production TypeScript/Vite build | Passed; JS 309.19 kB / 91.18 kB gzip; CSS 40.48 kB / 8.37 kB gzip |
| Ruff: services, ML, tests and new report scripts | Passed |
| `git diff --check` | Passed |
| Protected backend/content/ML/manifests/historical-report hashes | **189/189 unchanged** against the pre-edit snapshot |

The complete browser run includes the final corrected Phase 9.1C tests;
`corrections-browser.json` is the earlier draft failure record, not the final
verdict. The screenshot runner initially attempted an unavailable Python Playwright
module, then used the existing installed Node Playwright successfully; no dependency
was installed. Six feature-view captures use an isolated fresh backend process;
they do not request weather or model inference. Existing full-suite climate and
assistant checks exercise their normal configured runtime paths.
See [verification receipt](../reports/phase91c/verification.json),
[browser results](../reports/phase91c/browser.json) and
[preservation hashes](../reports/phase91c/preserved-evidence.json).

There is no installed separate ESLint runner; frontend static checking uses the
existing TypeScript build. Emulation is not real-device/screen-reader certification.
Synthetic IME checks are not a physical Bangla-keyboard study. Agricultural human
review, farmer outcomes and long-term climate prediction remain unverified.
This milestone does not claim a fresh nationwide weather audit or new AI advantage.

## Local commands and manual verification

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8772 --no-access-log
```

Open http://127.0.0.1:8772 . Keep one worker and the existing private `.env`.
Other local application instances are left untouched; restart your intended backend
after building to review a consistent version.

1. Home: verify one landscape hero, no form or old CTA, five photographic panels
   and footer. Read/open photo credits. Test 390px and desktop widths.
2. Choose weather through both navbar and primary panel. Submit a district/crop/
   stage without symptoms. Edit inputs: retained results keep their original
   context until a successful replacement. Test a failed request. Return home
   through the logo, then back/forward; refresh the dedicated weather URL.
3. Open `/#care`; confirm form focus below the header. From a weather result,
   use a source anchor and confirm that it does not navigate to the homepage.
4. Crop health: all three crops start with crop/symptoms only. On Aman select
   standing water or grain-ball observation; on potato select harvested-tuber
   marks. Answer the contextual stage question, including “জানি না”. An incompatible
   stage must explain the mismatch and block submission. No climate-stage value
   is silently inherited. Read the revised result title and one concise disclosure.
5. Calendar: crop precedes district. Search a supported district. Switch crops:
   Dhaka remains supported; Kishoreganj clears when switching tomato to potato.
   Feni does not appear among selectable calendar suggestions. Confirm actual
   region, crop, highlighted full seasonal span, limitation and original BAMIS link.
6. Tab through navigation and forms. Check lime active border without movement,
   visible focus, scrollbars, consistent page alignment and no clipped controls.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/phase91c
# Stop only your own server on 8772 first; starts/stops isolated test processes:
rtk proxy .venv/bin/python reports/phase91c/run_browser.py
```

Preserved boundaries: agricultural source content and partial calendar coverage,
MET compliance/cache/retry logic, API contracts, privacy, all historical evidence,
datasets/checkpoints and reserved evaluation images. Classifiers remain disabled
and were not executed. No commits, pushes, purchases, deployment or Phase 9.2.
