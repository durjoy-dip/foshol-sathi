# Phase 9.1E — interaction, usability and consistency

## Changes and causes

All features previously received one root `farm` object. This caused crop,
district and stage edits in one feature to change another. Weather retains its
existing submitted-result snapshot; assistant, health, calendar and educational
references now each have their own selection state through a small shared hook.
Registries remain shared. Selections survive in-app navigation independently;
refresh resets these private in-memory values. Conversations remain temporary.

Every crop selector starts with **আপনার ফসল বেছে নিন**. Empty selections cannot
submit. Growth-stage choices, health-option requests, reference entries and
calendar district availability remain empty/inactive until crop selection.
Calendar filtering still uses the unchanged verified regional registry and
clears incompatible districts without substitution.

The lime menu icon now transforms its same three lines into an X in **225ms**,
reversibly, with reduced-motion support. Existing 48px targets, selected-route
borders, Escape, focus, keyboard navigation and menu dismissal remain. The weather
homepage icon now uses the same lime accent as the other feature icons.

Footer branding duplication is removed. One tagline sits beside the original
photography-credit link in a compact wrapping footer. The shield trust statement
appears only on the homepage immediately before the footer. Feature-specific
diagnosis, preliminary-guidance and weather limitations remain.

Forecast blocks have **১ম সময়কাল / ২য় সময়কাল / ৩য় সময়কাল** headings,
time ranges, explicit complete/partial status, actual duration, precipitation,
temperature and humidity. Missing values remain unknown. The display does not
recalculate precipitation or extend forecast coverage. A partial interval is not
presented as a complete 24 hours. The legacy single-period representation only
claims completeness when its actual interval is 24 hours.

Shared date formatting uses full Bengali month names and Asia/Dhaka, with Bengali
numerals and 24-hour time. Recommendation numbers use one outlined forest circle,
size, stroke and typography; numbering is consistent across action groups.
The existing now/prepare/watch sections convey applicability/action timing,
without inventing urgency scores or making all recommendations equally urgent.

The assistant previously scrolled a bottom marker on both loading and turn
updates. A submitted-question placeholder now anchors the beginning of the new
turn beneath the fixed header. Response arrival updates that turn without a
second automatic scroll. Typing does not trigger scrolling. Suggested buttons
submit a supported question only after district and crop have been chosen.
Old messages remain; context changes abort outstanding requests and ignore stale
responses. The bounded history and server inference safeguards remain.

Relevant rain/temperature answers show only the first period through the shared
weather renderer's compact mode, including district, values, times and original
MET attribution. The full forecast remains in backend reasoning. The expandable
summary remains usable when data is unavailable; unrelated topics do not show
weather. Rendered review found inherited `.weather` flex layout squeezing the
new summary into columns on mobile; compact mode now uses a single readable column.

## Dhaka versus Sylhet investigation

`reports/phase91e/compare.py` starts an isolated fresh local process and makes
sequential actual requests, using the existing permitted provider configuration.
For each district, it uses **tomato / seedling / empty history**, with the same
three questions about tomorrow's rain, temperature/transplanting and irrigation.

Measured: both districts returned HTTP 200 and **available** weather for rain and
temperature. Irrigation skipped weather in both, as intended. Metadata, topics,
AI mode and latency are in `district-comparison.json`. No district-specific
provider or cache defect was reproduced, and no district workaround was added.
The supplied report did not include the original exact question/state/forecast
response; that historical discrepancy remains unverified. Shared selections and
stale context were confirmed defects that could change question applicability;
their correction must not be presented as proof of the original discrepancy's
specific cause. Tests also compare identical fixture contexts for both districts
and check an honest unavailable message.

## Unslop and scope

Method: [Unslop by Damir Sokolovsky](https://heydamir.design/unslop), CC BY 4.0;
installed [skill](/home/spidey/.codex/skills/unslop/SKILL.md).
Product: contextual agriculture for Bangladeshi farmers. Character: grounded,
warm, direct. World: fields and practical agricultural bulletins. Moments:
existing field photography and actual advice. Signature: forest outlines with
lime feedback. Spacing and grouping were tightened; colour, icons, text hierarchy,
focus and motion were refined only where requested. Existing photographic assets,
fonts, palette and scientific content were preserved. No new photography or
image-generation prompt was used.

No new screenshot/screencast was available in the Phase 9.1E turn. Existing
attached screenshots, Phase 9.1D captures and actual local rendering were used;
an unavailable recording was not reviewed. Rendered inspection includes desktop
and mobile weather/assistant/home views. Browser snapshots and receipts are saved
under the new milestone directory, leaving historical evidence untouched.

## Verification

Final actual counts and build results: `reports/phase91e/verification.json`.

| Check | Final result |
| --- | --- |
| Python regression suite | **493 passed**, 12.58 seconds |
| Browser suite, final per-group verdict | **167 passed**, 23 groups |
| Eight requested viewport widths | Passed in desktop/mobile Chromium projects |
| TypeScript/Vite production build | Passed; JS 311.64 kB / 92.47 kB gzip; CSS 44.83 kB / 9.18 kB gzip |
| Ruff and `git diff --check` | Passed |
| Protected backend/content/evidence snapshot | **189/189 unchanged** from Phase 9.1D |
| Phase 9.1D photographic asset hashes | **7/7 unchanged** |

Evidence: [verification receipt](../reports/phase91e/verification.json),
[final browser groups](../reports/phase91e/browser-final.json),
[live district comparison](../reports/phase91e/district-comparison.json),
[preservation check](../reports/phase91e/preservation.json).

Browser raw logs, initial failures and reruns are retained separately. Older tests
were updated to intentionally choose crops, and shared-selection expectations
were replaced with isolation checks. No API safety assertion was removed.

Initial checks found a missed footer removal, which was corrected. A failure-path
test incorrectly attempted crop selection before options loaded, and an animation
assertion expected one duration despite two animated CSS properties; both tests
were corrected. The full run and subsequent per-group reruns remain separately
recorded. Final verdicts use the latest completed group and never count duplicate
reruns as additional passing cases. Visual review also removed a doubled header
offset: the document already supplies scroll padding, so conversation turns now
use that offset rather than adding a second header height.

Coverage includes eight widths (360, 390, 440, 768, 1024, 1280, 1440, 1920),
menu animation/reduced motion, footer/trust placement, feature isolation,
unselected crops, all supported calendar selections, three periods/partial hours,
full month formatting, submitted-question scrolling, first-period summaries,
weather availability, unsupported content, fallback, real local model inference,
all 64 climate district selections, source linkage and no-classifier behavior.
Forecast fixtures are explicitly test data, not live observations or agronomic
ground truth. Actual comparison requests are recorded separately.

Screenshots: [home desktop](../reports/phase91e/home-1440.png),
[home mobile](../reports/phase91e/home-390.png),
[weather desktop](../reports/phase91e/weather-1440.png),
[weather mobile](../reports/phase91e/weather-390.png),
[assistant desktop](../reports/phase91e/assistant-1440.png),
[assistant mobile](../reports/phase91e/assistant-390.png).

## Local run and manual checks

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8772 --no-access-log
```

Open http://127.0.0.1:8772 using the existing private `.env` and one worker.

1. At 390px, open/close the menu repeatedly and with Escape. Check the reversible
   X transition and reduced-motion setting. Confirm all five destinations work.
2. Inspect the homepage trust section and compact footer. Open image credits.
3. In weather choose Dhaka/potato and submit. Visit each other feature: none may
   inherit that crop/district. Make different selections, return to weather and
   confirm its values/results remain original. Edit inputs and test failure/retry.
4. Confirm every crop selector starts empty after fresh page load; buttons cannot
   request crop-specific advice without a crop. Calendar shows only supported
   districts after crop choice and clears incompatible ones on crop change.
5. Read period headings, full month names, durations, missing values and sources.
   A partial period must state its shorter actual duration.
6. In assistant choose district and crop. Ask a rain question; then ask a follow-up.
   Each new turn should begin below the header. Type without submission and read
   earlier messages: neither should cause automatic scrolling. Check a suggested
   question, unavailable weather and an irrigation question without weather.
7. Compare the same rain question with tomato/seedling in Dhaka and Sylhet.
   Inspect the first-period summary and original source links. Do not expect
   identical forecast values or guaranteed external availability.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/phase91e
rtk proxy .venv/bin/python reports/phase91e/run_browser.py
```

No separate ESLint dependency is installed; TypeScript compilation remains the
frontend static check. Chromium emulation does not replace device/screen-reader
or farmer testing. Human agricultural review remains unconfirmed. Classifiers
stay disabled, and reserved images are not opened. No commits, pushes, public
deployment, package installations or subsequent phase are included.
