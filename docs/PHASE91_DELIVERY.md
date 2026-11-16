# Phase 9.1 — visual identity, homepage and shared navigation

Implemented in the existing React/TypeScript application. This is a frontend
milestone: backend logic, weather integration, API contracts, knowledge records,
model safeguards and historical evaluation evidence are unchanged.

## Design audit and direction

The previous interface already had a restrained palette, a recognizable sprout
mark and self-hosted Bengali typography. Its main weaknesses were a centered,
form-led introduction, tomato-only artwork despite multi-crop support, different
headers between routes and supporting features discovered mostly near the footer.
It did not need gradients, decorative statistics or dashboard components.

The user explicitly requested implementation of the photographic redesign and
provided its direction; no additional direction approval was necessary.

- **Product:** weather-aware crop care for Bangladeshi farmers.
- **Character:** grounded, warm, direct.
- **World:** field paths, seasonal light and agricultural bulletins.
- **Moments:** a documentary farm photograph and the real advisory form.
- **Signature:** a short field-edge rule at section openings; a contrast-safe
  underline identifies the active feature.

Methodology: [Unslop](https://heydamir.design/unslop), by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), CC BY 4.0. Local instructions:
`/home/spidey/.codex/skills/unslop/SKILL.md`.
The [BRAC reference](https://innovation.brac.net/fif/innovationchallenge/) informed
photographic emphasis, clear hierarchy and restrained editorial composition.
No BRAC assets, branding, copy, dates or competition claims were copied.

## Nine design passes

1. **Spacing:** a 4px rhythm, 16px mobile edges, 32px desktop edges, tighter hero,
   grouped district/crop/stage controls and a direct anchor to the actual form.
2. **Color:** forest `#123D2D`, leaf `#357A45`, lime `#D5E85B`, warm ivory
   `#F5F5EC`. Harvest yellow is reserved as a token rather than added decoration.
   Text roles use forest-tinted dark neutrals; lime is used on dark surfaces or
   as a non-text section marker. Active navigation uses darker leaf green.
3. **Icons:** existing Lucide line icons, consistent 18px feature icons and 1.5
   stroke. Original sprout identity retained, including the favicon.
4. **Copy:** short Bangla climate-first headline and primary action; all three
   supported crops are named. Health remains symptom-based, calendars retain
   regional applicability, and forecasts are described as available information.
5. **Type:** existing local Noto Sans Bengali retained; 18px base, readable line
   spacing, 400/500 weights with restrained brand emphasis. No new font service.
6. **Layout:** asymmetric photographic hero, real form before feature overview,
   a dominant climate feature and three editorial supporting rows. On mobile,
   four text-and-icon navigation links remain visible in a two-column layout.
   This intentionally favors discoverability over a hidden hamburger menu.
7. **Details:** modest 4px surface corners, quiet borders, visible keyboard focus,
   route-aware titles and active navigation, shared footer and accessible skip link.
8. **Photography:** authentic Bangladesh photographs replace the static tomato
   illustration. Optimized local WebP assets, responsive sizes and source credits.
9. **Motion:** short named color transitions only; reduced-motion preference
   disables transitions/animations. No parallax, bouncing or decorative loading.

## Implemented components and preserved behavior

- `ApplicationShell.tsx`: consistent header, all four feature links, skip link,
  active state, route title/focus behavior and footer across home, assistant,
  crop health, calendar and initial-options failure states.
- `HomeSections.tsx`: photographic hero, real-form CTA and feature overview.
- `identity.css`: shared palette, typography, controls and responsive homepage.
- `FarmContext.tsx`: presentation wrappers group the existing controls; handlers,
  IDs, registry options and crop/district/stage state are preserved.
- Existing main, assistant and supporting views use the shared shell. Their
  submission, conversation, weather, source and safety behavior is retained.
- All four destinations are visible without reaching the footer. Route changes
  retain the existing shared farm context; fresh page loads intentionally do not
  promise persistent preferences or conversations.
- No new dependencies, API fields, data stores, classifiers or external services.
- Detailed result, chat, crop-health and calendar compositions remain for Phase
  9.2. Existing source links, uncertainty, review status and weather provenance stay.

## Photography provenance, permission and size

Both photographs were verified as available under the
[Unsplash License](https://unsplash.com/license), which permits downloaded images
to be used and modified, including commercially, subject to its restrictions.
No Unsplash+ assets or API integration are used. These are local static downloads,
not runtime hotlinks. Publisher location descriptions are attribution evidence,
not independent field verification.

| Use | Photographer and source | Publisher location | Local variants |
| --- | --- | --- | --- |
| Hero | [Ashraful Haque Akash](https://unsplash.com/photos/man-in-blue-t-shirt-planting-rice-on-fields-MuiC_cZL80Q) | Araihazar, Narayanganj, Bangladesh | 640px: 39,976 B; 1280px: 104,952 B |
| Climate feature | [Tulsie Chandra Barman](https://unsplash.com/photos/vast-green-rice-fields-under-a-clear-sky-9on4UaUc4i8) | Bangladesh; Depression Road, PSTU | 640px: 11,276 B; 960px: 27,032 B |

Only resizing, cropping and WebP compression were applied. No generated images,
color filters or composite farmer scenes. The pictured farmer is not represented
as a user, endorser or testimonial. Rice photographs do not establish season or
variety; Aman applicability comes from existing knowledge records, not the image.

All four image variants total **183,236 bytes**; a browser normally selects one
variant per photograph. Hero priority is high; the lower photograph loads lazily.
Intrinsic dimensions reserve layout space. Slower-network suitability was
addressed through payload size and local assets, not a claimed measured 3G score.
Production JS: **265.97 kB / 80.49 kB gzip**; CSS: **32.38 kB / 6.94 kB gzip**.
These build figures exclude photographs and existing font files.

Hash receipts and derivative dimensions are in
`apps/web/src/assets/photography.json`; public credits are available at
`/licenses/PHOTOGRAPHY.txt` and next to each photograph.
An earlier Pexels download returned HTTP 403 and was abandoned; none of its assets
are used. The successful Unsplash downloads use their verified source pages.
No image generation prompt was written.

## Verification

Evidence is isolated in `reports/phase91/`; historical reports were not rerun.

| Check | Actual result |
| --- | --- |
| Existing Python suite before edits | 215 passed |
| Python regression suite after frontend edits | 215 passed |
| Full browser suite, fresh server per group | 69 passed, 13 groups |
| Phase 9.1 responsive widths | 360, 390, 440, 768, 1024 and 1440px |
| Browser projects | Chromium desktop and Chromium mobile emulation |
| Frontend production build | Passed TypeScript and Vite build |
| Ruff: services, ML, tests and new browser runner | Passed |
| Git whitespace check | Passed |
| Homepage follow-up including lazy-photo loading | 20 passed; targeted rerun, not 20 new unique cases |

Final captures: [desktop](../reports/phase91/homepage-desktop.png) and
[mobile](../reports/phase91/homepage-mobile.png). The
[verification receipt](../reports/phase91/verification.json) summarizes the runs;
`protected_files.json` records unchanged hashes for 115 existing protected files.

The full browser suite includes the existing weather-first workflow, assistant,
multi-crop/context, corrected water observations and disabled-image-classifier
regressions. New checks exercise all four routes at all six widths, retain farm
context between feature switches, run actual advisory requests in auto AI mode,
verify labelled deterministic fallback, and check no horizontal overflow.

Additional checks cover keyboard skip/focus behavior, reduced motion, primary
text/action contrast at least 4.5:1, initial-options retry, missing-photo recovery
and scroll-triggered loading of the secondary photograph. Final full-page captures
wait for the lazy image rather than mistaking an offscreen unloaded image for a
design gap. The targeted homepage suite was rerun after this capture improvement;
its separate receipt is `reports/phase91/homepage-browser.json`.

An initial build failed because TypeScript lacked Vite asset declarations for
WebP imports. `vite-env.d.ts` corrected this; the final production build passed.
No existing test or safety check was weakened.

This is engineering verification, not complete WCAG certification, real-device
Safari/Firefox testing, farmer usability testing or agricultural expert review.
Weather fixture cases remain explicitly labelled test data. Live-provider behavior
is inherited from the existing compliant backend; no mock forecast was added to
the public homepage and no new provider approval or agronomic outcome is claimed.

## Run locally

From the repository root with existing dependencies and ignored `.env`:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8768 --no-access-log
```

Open **http://127.0.0.1:8768**. Use one server worker. Existing weather contact and
terms settings remain private; fresh installations must configure their own valid
provider identification and acceptance as documented in `.env.example`.

Verification commands:

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/ruff check services ml tests reports/phase91/run_browser.py
# Stop your own server on 8768 before the isolated browser runner:
rtk proxy .venv/bin/python reports/phase91/run_browser.py
```

The runner starts and stops only its own processes. It refuses to reuse an occupied
port. It writes current Phase 9.1 evidence only. Do not run older evidence scripts
to verify this frontend because they can overwrite historical milestones.

## Manual verification and one-minute walkthrough

1. **0:00–0:10:** open the homepage; verify the farmer photograph, short climate
   headline and four immediately visible navigation entries. Select the primary
   hero action: focus/scroll should land on the real farm-information form.
2. **0:10–0:30:** find Dhaka, choose Aman rice and a known or unknown growth stage.
   Request guidance without symptoms. Inspect actual available weather, sources,
   uncertainty and AI-versus-source-lookup status. Weather may be unavailable;
   this must be labelled rather than replaced by invented values.
3. **0:30–0:40:** open কৃষি সহায়ক; confirm district/crop/stage carry across. Ask a
   supported crop question. Change crop and check that existing context isolation
   remains. Do not imply that photographic illustrations are analyzed.
4. **0:40–0:50:** open ফসলের স্বাস্থ্য; manual observations remain available, with
   no photo diagnosis. Open ফসলের ক্যালেন্ডার and retain Dhaka-region limitations.
5. **0:50–1:00:** return through the climate navigation entry; confirm the form is
   quickly accessible. Open a photo credit or the footer licence link.

Also resize to all six listed widths, check the two-column mobile navigation,
keyboard-tab from the skip link, visible control focus and 48px-or-larger primary
touch targets. Scroll to the lower field photograph so lazy loading can complete.
Try a slow network and disabled image requests: the real form remains operable.

## Boundaries and remaining manual work

No backend or knowledge changes, reserved evaluation access, model training,
classifier execution, external deployment, commits or pushes. Experimental vision
remains disabled after its failed gate. No statistics, testimonials, guaranteed
outcomes, fabricated weather or diagnosis claims were introduced.

Phase 9.2 remains unstarted. Farmer readability/usability sessions, real-device
browser coverage and human agricultural/Bangla review still need people. Photo
attribution is supplied; no replacement image or additional paid service is needed
to run this milestone locally.
