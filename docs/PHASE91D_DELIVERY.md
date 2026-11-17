# Phase 9.1D — mobile navigation, photography and Bengali copy

## Delivered

The previous 236px mobile header is now a fixed 64px bar with the lime
wordmark and a 48px hamburger button. The five links expand below it without
changing the content offset. Their icons and lime active border remain.
Destination selection closes the menu; Escape closes it and returns focus to the
button. Tabbing beyond the header closes it. The menu scrolls within a short
viewport. Existing desktop and tablet navigation are retained.

Home uses a real aerial Bangladesh landscape by Hasib Dinar. The crop-health
panel now shows a farmer tending/weeding a rice field; the calendar panel shows
a rice harvest. The supplied aerial picture was a composition reference only:
its redistribution permission was not supplied, so it was not copied. The chosen
hero is a top-down scene rather than an exact horizon-level match. No AI imagery,
BRAC assets or embedded watermark removal was used.

Homepage credit overlays have been removed. The persistent footer link
**ছবির উৎস ও স্বীকৃতি** opens `/licenses/PHOTOGRAPHY.txt`, which identifies all
six current homepage uses, authors, sources, licences and modifications.
Scientific-library citations, image credits and MET Norway attribution remain.

Weather results highlight **জেলা**, **ফসল** and growth stage from the successful
submission, independently of edited inputs. The existing pending-context warning,
retained-result behavior and response-race checks remain.

The existing Lucide feature icons now accompany all five homepage titles and
dedicated page headings. Favicon sprout strokes are lime on forest green.
Home's tab title is exactly **ফসলসাথী**; feature titles use **Feature | ফসলসাথী**.
Source-linked preliminary guidance, fallback and classifier boundaries remain.

## Unslop and rendered-reference review

Method: [installed Unslop skill](/home/spidey/.codex/skills/unslop/SKILL.md),
by Damir Sokolovsky (@heydamir), [CC BY 4.0](https://heydamir.design/unslop).
This is a focused continuation of the existing brand, not a replacement system.

The supplied screenshots were reviewed. The actual [BRAC reference](https://innovation.brac.net/fif/innovationchallenge/)
was opened in Chromium and captured before implementation:
[rendered reference](../reports/phase91d/brac-reference.png).
Its photographic storytelling, strong left-aligned hierarchy and quiet navigation
informed the refinement; proprietary content and imagery were not reused.

- Product: contextual agricultural guidance for Bangladeshi farmers.
- Character: grounded, warm, direct.
- World: Bangladesh's fields and practical agricultural bulletins.
- Moments: the landscape and actual farm-care content.
- Signature: restrained lime route borders and field-edge rules.

Spacing reduces navigation obstruction; forest/cream colours retain contrast;
icons share the existing family; copy is shorter; Bangla type remains local and
readable; content grouping emphasizes submitted context; menu focus and selected
states are explicit; photography is authentic; no new decorative motion is added.
Actual desktop/mobile homepage and feature captures were reviewed during the
milestone. No image-generation prompts were used.

## Bengali language audit

Reviewed navigation, home, forms, assistant, health, calendar, references,
loading/errors, limitations, canonical agricultural records and dynamic template
strings. The extracted record inventory is preserved in
`reports/phase91d/bengali-content-inventory.txt` (an audit input, not a claim that
every phrase needed changing).

Changes include replacing the awkward “আবহাওয়ার যত্ন আগে” heading; explaining
the assistant in ordinary Bangla instead of “সমর্থিত”/“অনুসরণী”; describing
district reference-point forecasts plainly; changing “মানবীয় পর্যালোচনা” to
“পর্যালোচনা”; improving the pending-result warning; and correcting an ASCII full
stop and chemical-dose wording in the assistant's refusal template. Weather
timestamps use Bengali numerals, 24-hour time and explicit “বাংলাদেশ সময়”
instead of mixed AM/PM and ambiguous BST. Temperature, humidity and rainfall units
remain scientific units. Original source titles, quoted passages, disease names,
regional periods, applicability conditions and precaution facts are preserved.
These copy edits do not establish agricultural expert or native-user validation.

## Image provenance

| Use | Photographer and original | Licence |
| --- | --- | --- |
| Hero, `phase91d-hero-*` | [Hasib Dinar — Green Trees and Meadow, Dhaka](https://www.pexels.com/photo/green-trees-and-meadow-16408959/) | [Pexels](https://www.pexels.com/license/) |
| Health panel, `phase91d-health-*` | [Salauddin.hossain — Farmer is picking up the tares from paddy field](https://commons.wikimedia.org/wiki/File:Farmer_is_picking_up_the_tares_from_paddy_field.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Calendar panel, `phase91d-calendar-*` | [Balaram Mahalder — Farmer of Bangladesh](https://commons.wikimedia.org/wiki/File:Farmer_of_Bangladesh.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

Pexels and Unsplash permit use without attribution; voluntary credit is retained.
Creative Commons permits reasonable attribution placement: this implementation
uses the readily visible footer credits link, with author, source, licence and
modification notice. ShareAlike derivatives retain their respective licences.
The retained reference-panel photo's CC BY 3.0 US credit is also in the central
file; the educational library continues to show its own image/source links.
People pictured are illustrative and are not claimed as users or endorsers.

Source URLs, original dimensions/download hashes and derivative hashes/sizes:
[photography receipt](../reports/phase91d/photography.json).
The hero uses local 640/1280/1920px WebP variants (73,486 / 305,520 / 712,544
bytes); the new panels use 480/960px variants and lazy loading. CSS crops them
responsively. No full-size originals are shipped. The larger detailed hero is
a bandwidth tradeoff, with a smaller responsive source available on mobile.

## Verification and previews

Final counts are recorded in `reports/phase91d/verification.json` and
`browser.json`. Initial failures are retained in `browser-initial.json`.

| Final check | Measured result |
| --- | --- |
| Python regression suite | **493 passed**, 7.21 seconds |
| Browser suite, final per-group verdict | **145 passed**, 21 groups; failed group rerun passed |
| Eight-width feature/menu/title/photo checks | Passed in desktop and mobile Chromium projects |
| TypeScript and Vite production build | Passed; JS 309.67 kB (91.85 kB gzip), CSS 42.24 kB (8.70 kB gzip) |
| Ruff | Passed for services, ML, tests and new milestone scripts |
| Whitespace check | `git diff --check` passed |

The project has no separate ESLint script installed; TypeScript compilation is
the existing frontend static check. No new linter dependency was introduced.
See [final verification receipt](../reports/phase91d/verification.json) and
[final browser evidence](../reports/phase91d/browser-final.json).

Those included tests expecting always-visible mobile navigation and a keyboard
focus assertion run after pointer input. Tests now open the compact menu and
activate keyboard modality before checking focus. No safety checks were relaxed.
The resumed full run also caught a retry test that opened the menu to inspect
links, then tried to click the covered retry control. It now closes the menu
with Escape first. `failed-groups-rerun.json` records that group's rerun;
`browser-final.json` combines the final verdict for each group without counting
rerun successes twice. An isolated screenshot retry encountered a recently closed
port in TIME_WAIT; its probe now uses SO_REUSEADDR while continuing to reject an
actively occupied port. No unrelated process was stopped.

Screenshots: [desktop home](../reports/phase91d/home-1440.png),
[mobile home](../reports/phase91d/home-390.png),
[desktop weather](../reports/phase91d/weather-1440.png),
[mobile weather](../reports/phase91d/weather-390.png),
[mobile health](../reports/phase91d/health-result-390.png),
[mobile calendar](../reports/phase91d/calendar-390.png).
Also: [mobile menu](../reports/phase91d/menu-390.png),
[submitted-district desktop result](../reports/phase91d/result-1440.png),
[submitted-district mobile result](../reports/phase91d/result-390.png).
The latter are viewport captures because full-page screenshots taken after
scrolling can place fixed headers misleadingly within the composite image.
An actual configured request returned **available** MET Norway weather for
**Gaibandha / potato**, with local `ai_selection`; timestamped forecast metadata
is saved in `result-390.json` and `result-1440.json`. This verifies this request,
not continued availability or a nationwide weather audit.
Historical before views remain in [Phase 9.1C](PHASE91C_DELIVERY.md).

Requested responsive widths: 360, 390, 440, 768, 1024, 1280, 1440, 1920px.
Browser tests cover navigation, headers, titles, image loading, overflow,
three-crop guidance, partial calendar coverage, district combobox, IME guards,
assistant follow-ups, fallback and retained-result/race behavior.
Fixture forecasts are engineering test data, not live observations. This phase
does not claim a new 64-district live-weather audit. Chromium emulation is not
physical-device, screen-reader or farmer usability certification.

Preservation receipt: `preservation.json` compares 189 protected files with the
Phase 9.1C snapshot. **184 remain byte-for-byte unchanged**; the five expected
changes are wording only in API weather/main/assistant messages and health/calendar
review-status text. Historical reports, model machinery and manifests in that
snapshot remain unchanged. Original datasets/checkpoints and reserved images were
not opened or modified by this task.

## Run and manually verify

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8772 --no-access-log
```

Use the existing private `.env`, one worker, and http://127.0.0.1:8772.

1. At 390px, confirm the compact header. Open the menu with keyboard/Enter,
   tab through five links, press Escape and check return focus. Select each link
   and confirm closure, visible page heading, correct title and active border.
2. Return home using the logo. Check all six photos and footer credits link.
   Inspect desktop and mobile crops; verify there are no credit overlays.
3. Submit weather for Gaibandha and potato. Check the highlighted district/crop.
   Edit the district: the old submitted district must remain highlighted with a
   pending-input warning until a successful replacement. Test failure/retry.
4. Check forecast dates, units and Bangladesh time, and original MET attribution.
5. Exercise tomato, Aman and potato health symptoms, contextual stage questions,
   calendar filtering/season span, assistant soil-moisture follow-up, and source
   links. No image classifier should appear.
6. Check keyboard focus, browser back/forward/reload, and the eight viewport widths.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/phase91d
rtk proxy .venv/bin/python reports/phase91d/run_browser.py
```

The runner owns only its isolated local processes. No dependencies, crop support,
models, forecast calculations or agricultural decision rules were added.
Historical evaluation evidence and reserved images were not used for inference.
No commit, push, public deployment or subsequent phase was performed.
