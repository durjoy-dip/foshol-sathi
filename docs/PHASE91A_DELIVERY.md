# Phase 9.1A — functional corrections and weather reliability

Roadmap paused for this patch; Phase 9.1B and Phase 10 are not started.

## Confirmed causes and corrections

| Issue | Confirmed cause | Implemented correction |
| --- | --- | --- |
| District selection | Search filtered a separate native select. Search text and selection could disagree; Enter was not intercepted. Unicode matching used raw substrings. The exact reported Kurigram sequence was not independently reproduced. | Shared `DistrictCombobox.tsx` on every farm-context form: 64 canonical districts, Bengali/English matching, normalized spelling, exact-before-prefix-before-substring ranking, explicit selection, no results, arrows, Enter, Escape and composition guards. No unrelated district is silently selected. Parent farm state remains authoritative; local text is an uncommitted query. Editing clears the selected ID until a suggestion is selected; blur restores the committed label. |
| Header | Header was in document flow; anchor offsets assumed no persistent header. | Fixed forest header, lime wordmark/sprout, ivory links and lime active underline. ResizeObserver measures actual header height into a CSS property; page padding and scroll padding account for wrapped mobile navigation. A separate small anchor margin avoids double-counting header height. |
| Results disappear | Every district/crop/stage change and submission explicitly called `setResult(null)`. | Keep the last success during edits, loading and failures. Store submitted district/crop/stage/observations separately. Show the original context and a changed-input notice. Commit replacements only on a successful current request. Abort superseded work and use a monotonic request/context token to ignore late success/error/finally handlers. |
| Assistant scroll | Initial empty conversation and context-reset effects triggered unconditional bottom scrolling. | Scroll conversation only when turns exist or a request is loading. Shared feature navigation retains top/focus behavior; initial route and browser back/forward are tested. |
| Edit action | Text-styled control cleared results and scrolled to an unfocused heading. | Bordered, keyboard-accessible button preserves selections and results, scrolls to the form below the header, then focuses the district input without a second scroll. |
| Weather outages | A transport timeout caused a three-hour persisted outage, indistinguishable from HTTP/provider failures in logs. Request timeout was three seconds (six-second overall). | Eight-second request timeout and twelve-second overall bound; privacy-safe exception codes and cached HTTP status. Future transport failures wait at least 60 seconds before demand-driven retry, preserving later provider expiry. No automatic retry loop. HTTP refusal cooldowns remain longer; 403/429 now apply across districts through a persisted provider backoff. |
| Weather-only copy | Main results always included disease-specific notice, limitations and referral text, even with no symptoms. | Contextual forecast, supplied crop/stage, partial/unknown weather and preliminary-review limitations. Disease cautions/referrals remain when observations are supplied; health module safeguards are retained. |

Files: `apps/web/src/{ApplicationShell,DistrictCombobox,FarmContext,Assistant,main}.tsx`,
`apps/web/src/identity.css`, `services/api/{weather,main}.py`.
No new dependencies or API schema fields; existing API contracts and crop logic retained.

## District names and matching

Canonical Bengali names and English IDs come from `content/locations.json`, with
its existing source, licence and reference-point limitations. Matching normalizes
Unicode NFKC, Bengali nukta variants, long/short vowel spellings, spaces,
punctuation and case. It never modifies coordinates or the displayed canonical name.

Historical English aliases for five renamed districts are supported by the
[official gazette](https://www.dpp.gov.bd/upload_file/gazettes/26175_59471.pdf):
Chittagong/Chattogram, Comilla/Cumilla, Barisal/Barishal, Jessore/Jashore and
Bogra/Bogura. Jhalakhati is supported by the
[BBS atlas index](https://bbs.gov.bd/pages/static-pages/6922e05a933eb65569e26a69).
Chapai Nawabganj is documented on the
[UK government district map](https://assets.publishing.service.gov.uk/media/5d08e0bee5274a778a3f3791/190610_FCO_303_-_Bangladesh_pdf.pdf).
Unverified additional transliterations are not claimed as comprehensive coverage.

## Weather: complete audit, incomplete availability

**64 districts checked through the actual application pipeline: 41 available,
23 unavailable. This is not 64/64 verified live success.**

See the [district-by-district report](../reports/phase91a/DISTRICT_WEATHER.md) and
[full measured results](../reports/phase91a/district-weather.json), including
coordinates, acquisition status, error codes, forecast intervals, retrieval and
generation times, humidity and temperatures where available.

The initial restricted-network audit attempt was stopped after transport failures;
nine district cooldowns were created during that attempt. The permitted-network
run honored them. Those nine results are environment-blocked, not proven provider
outages. Six additional districts had older failed-request cooldowns without error
metadata. Eight permitted requests timed out. Available results include both live
responses and still-valid cached real forecasts.

Feni and Khagrachhari both had prior cooldowns without payload or diagnostic
metadata. Their current unavailability is verified; its original network/provider
cause remains **unverified**. Their registry coordinates are unchanged. No fixture,
adjacent district or invented value fills a missing forecast. Retry after the
recorded timestamps with working network access; do not erase caches.

Current [MET terms](https://api.met.no/doc/TermsOfService) and
[FAQ](https://api.met.no/doc/FAQ) were re-read. Existing explicit human acceptance,
legitimate private contact, identifying User-Agent, backend proxy and CC BY 4.0
attribution remain. Requests are sequential, paced, bounded and cached; Expires,
If-Modified-Since and Retry-After handling remain. Response coordinates, UTC
timestamps, units, freshness, monotonic sequence, finite values and non-overlapping
precipitation intervals use the existing validator. Partial periods stay partial.
All 64 registry-to-response mappings are also tested with explicitly labelled
structural fixtures; that is not independent coordinate surveying or live evidence.

## Frontend review

Used the installed Unslop methodology in polish mode: retained the Phase 9.1
photography, editorial structure, Bengali font and palette. Product: contextual
crop care for Bangladeshi farmers. Character: grounded, warm, direct. World: field
paths and agricultural bulletins. Moments: real farm photography and the working
form. Signature: field-edge rules and an active navigation underline.

Spacing, color, icons, copy, typography, layout, control details, existing imagery
and reduced-motion behavior were checked without starting another redesign.
Credit: Unslop by Damir Sokolovsky (@heydamir), CC BY 4.0,
https://heydamir.design/unslop . The skill was read from
`/home/spidey/.codex/skills/unslop/SKILL.md`.

## Verification and scope of evidence

- Before modifications: **215 Python tests passed**.
- Final Python suite: **282 passed**, including 64 coordinate-response fixture
  cases, provider-wide refusal/backoff and bounded transport retry.
- Full browser regression suite: **87 passed**, across desktop and mobile
  Chromium emulation. Existing climate, assistant, multi-crop, water-observation,
  source/fallback and disabled-classifier checks are retained.
- Targeted correction suite reruns are separate in `corrections-browser.json`;
  these repeat cases and are not added to the unique total.
- Responsive checks: **360, 390, 768, 1024, 1280, 1440 and 1920px**, all four
  routes, fixed-header placement, anchor focus and no horizontal overflow.
- Combobox tests select every district; cover Bengali text, English, spelling,
  punctuation, IME composition events, no-results, arrows, Enter and Escape.
- Result tests cover retained old context, changed inputs, loading/failure,
  late cancelled responses, successful replacement and edit-button focus.
- TypeScript/Vite production build, Ruff and whitespace checks passed.
  There is no installed frontend ESLint script or separate frontend unit-test
  runner; frontend static verification is the existing TypeScript build, and
  behavior verification uses Playwright. No new lint dependency was introduced.

Initial browser failures were native `selectOption` test calls against the new
combobox. Tests were updated to select actual suggestions, not bypass the UI or
weaken behavior assertions. Final runs passed. Historical reports are preserved;
new logs and receipts live only in `reports/phase91a/`.
`preserved-evidence.json` checks 66 tracked historical evidence, manifest,
knowledge/location registry and API-schema files against HEAD; all are unchanged.

IME checks use browser-dispatched composition events, not a physical Bangla
keyboard. Browser checks are Chromium/emulation, not complete Safari/Firefox,
screen-reader or real-device certification. No agricultural expert validation or
farmer outcome is claimed. Local AI and deterministic fallback are exercised by
the existing suite; image classifiers remain disabled and were not executed.

## Startup and manual retest

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8768 --no-access-log
```

Open http://127.0.0.1:8768 with the existing private `.env`; one server worker.

1. At desktop and mobile widths, scroll every feature. Forest navigation stays
   visible; lime branding and keyboard focus remain readable. Enter each feature
   from navigation and browser back/forward: title and district should be visible.
2. Open the main form. Type `ঢাকা`, select with Enter: it must show ঢাকা, never
   Kurigram, and must not submit. Try `Dhaka`, `খাগড়াছড়ি`, `ফেনি`, and `Comilla`.
   Test arrows, Escape, mouse/touch and a real Bangla IME. A nonsense query must
   show no results and never silently select a district.
3. Submit Dhaka/tomato/unknown stage without symptoms. Read original result context,
   actual weather or honest unavailable state, sources and contextual limitations.
4. Edit district, crop and stage. Existing results remain explicitly labelled with
   their submitted context and a changed-input notice. Submit: old results stay
   during loading, replace only on success, and remain on network failure.
5. With browser network throttling, start a request, then change the form. Its late
   response must not replace the prior result. Submit current inputs to replace it.
6. Click **নতুন করে তথ্য দিন**. Selections and results remain; focus returns to the
   district field below the fixed header.
7. Verify crop health still gives symptom precautions without image diagnosis;
   calendar regional scope, assistant clarification and source citations remain.
8. Check Feni and Khagrachhari after their audit cooldown timestamps. If unavailable,
   preserve the error/cooldown evidence; do not claim a verified live forecast.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/phase91a
# Stop your own server on 8768 before running isolated browser tests:
rtk proxy .venv/bin/python reports/phase91a/run_browser.py
# Requires permitted network; respects all existing cache/backoff state:
rtk proxy .venv/bin/python reports/phase91a/verify_weather.py
```

For a follow-up weather run, preserve the existing JSON first under a dated name.
Remaining manual actions: reverify unavailable districts after cooldowns with
working network, real-IME/device/screen-reader checks, and agricultural review.
No commits, pushes, purchases or deployment. Historical datasets, models, reserved
images and evaluation results were not changed or opened.
