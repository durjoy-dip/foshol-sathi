# Final pre-deployment UI and functional corrections — 18 November 2026

## Root causes and changes

- **Assistant midnight reference:** the API's `calendar_day` is a date-only
  `YYYY-MM-DD`. The frontend appended `T00:00:00+06:00` and passed it through a
  date-and-time formatter, creating the unwanted `00:00` in the reference label.
  A dedicated date-only formatter now displays that label without time. Actual
  interval, generation and retrieval timestamps keep Asia/Dhaka conversion.
- **Legitimate midnight boundary:** backend `forecast(..., calendar_day='tomorrow')`
  intentionally calculates tomorrow's Bangladesh midnight, converts to UTC and
  passes that start into `validate`. The validator matches original MET UTC
  timeseries rows and aggregates nonoverlapping precipitation intervals. No
  forecast arithmetic, timezone, source timestamp or horizon was changed.
- **District hierarchy:** the compact assistant panel now uses a restrained
  lime-edged forest-green district label, including its unavailable state.
- **New conversation:** a visible secondary outlined button with the existing
  icon family and 48px minimum touch height replaces the quiet text action.
  Reset clears messages, question and structured conversation context, retains
  the selected crop/district, and focuses the question field. It remains disabled
  during an outstanding request.
- **Health result navigation:** there was no post-render result scroll effect.
  A result-dependent effect now waits one animation frame, scrolls the rendered
  heading below the fixed navbar and focuses it without a second focus scroll.
  It repeats for new response objects, changed crops and changed symptoms, and
  respects reduced motion. Regression tests also exposed browser scroll clamping
  for short desktop results; the result reading area now provides sufficient
  height to align its heading. Failed requests do not trigger result navigation.
- **Disease-example return action:** each example ends with a compact “ফসল
  পরিবর্তন করুন” button. It returns to and focuses the actual crop selector,
  using reduced-motion-aware scrolling and existing header offsets. It is in
  normal document flow and does not obstruct the menu or examples.
- **Technical copy:** removed the WebP notice, repeated review-status paragraph
  and duplicate bottom acknowledgements link from the reference interface.
  Author/original-image/licence links stay beside every image. All nine detailed
  modification and licence records remain in `DISEASE-IMAGES.txt` and are now
  also included in the footer's central `PHOTOGRAPHY.txt`. Source descriptions,
  scientific citations, crop scope and non-diagnostic safety explanations remain.

## Actual timestamp trace and AI/weather verification

`reports/predeployment-ui/live-timestamp-trace.json` records two actual local
browser workflows (390px and 1440px), using tomato/Dhaka and the supported question
“আগামীকাল বৃষ্টি হলে কী করব?”. Both returned **available** weather and
**ai_selection**, not mocked model output. The cached original MET timeseries
includes **2026-11-18T18:00:00Z**, matching API
**2026-11-18T18:00:00+00:00**. That instant is **19 November 2026, 00:00 in
Bangladesh**, a legitimate requested calendar-day boundary. The reference now
reads **যে দিনের পূর্বাভাস: ১৯ নভেম্বর, ২০২৬**, while interval midnight remains.
Original provider update time, API intervals and rendered label are retained in
the receipt. Existing provider caching/identification/consent are preserved;
cached weather was reused where applicable. Captured page/console errors: **0**.
These checks establish functioning requests, not an AI quality advantage,
agricultural validation or guaranteed external availability.

## Scope and Unslop review

Focused polish using [installed Unslop](/home/spidey/.codex/skills/unslop/SKILL.md),
by [Damir Sokolovsky](https://heydamir.design/unslop), CC BY 4.0.
Product: practical contextual guidance for Bangladeshi farmers. Character:
grounded, warm, direct. World: fields and agricultural bulletins. Moments:
existing photography and actual advice. Signature: forest outlines with lime
context emphasis. Spacing, hierarchy, consistent icons, concise copy, focus and
motion were refined only for the requested controls. No new imagery or prompts.
No new screenshot/screencast was available in this turn; previous references and
actual rendered pages were inspected instead of claiming review of a missing file.

Backend architecture, agricultural records, weather calculations, API contracts,
photographic assets and historical evidence remain unchanged. Experimental image
classification stays disabled. No training, reserved-image inspection, dependency
installation, public deployment, commit or push was performed.

## Files changed

- `apps/web/src/WeatherOutlook.tsx` — district emphasis and date-only reference.
- `apps/web/src/dates.ts` — date-only formatting beside the existing timestamp formatter.
- `apps/web/src/Assistant.tsx` — discoverable, accessible reset action.
- `apps/web/src/Supporting.tsx` — post-render heading focus/scroll.
- `apps/web/src/DiseaseLibrary.tsx` — return controls and removal of technical notices.
- `apps/web/src/identity.css` — focused context/button/result styles.
- `apps/web/public/licenses/PHOTOGRAPHY.txt` — complete central reference credits.
- `apps/web/tests/predeployment.spec.ts` — regression coverage for these corrections.
- `reports/predeployment-ui/` and this report — new verification evidence only.

## Verification and manual checks

Actual final counts are recorded in `reports/predeployment-ui/verification.json`.

| Check | Actual final result |
| --- | --- |
| Python tests | **493 passed**, 6.86 seconds |
| Browser checks, final per-group verdict | **179 passed**, 25 groups; corrected desktop and final mobile reruns passed |
| TypeScript/Vite production build | Passed; JS 313.26 kB / 92.85 kB gzip; CSS 45.68 kB / 9.32 kB gzip |
| Ruff and whitespace checks | Passed |
| Actual captured AI/weather workflows | `ai_selection` and available weather at 390px and 1440px |
| Captured console/page errors | **0** |
| Protected backend/content/historical-evidence snapshot | **189/189 unchanged** |

The first full run's short-result desktop failures remain in `browser.json`;
the successful corrected desktop group is in `failed-groups-rerun.json`, with
post-fix mobile coverage in `mobile-final.json`. `browser-final.json` combines
these per-group results without double-counting reruns. No unresolved automated
failures remain. Final screenshots were reviewed for readable district emphasis,
visible health headings and unobstructed return controls.
Raw failures and final per-group reruns remain in separate JSON reports. No checks
were weakened to obtain a pass. A short-result desktop alignment failure prompted
the additional reading-area fix; it is not hidden from the evidence.

The full browser suite covers all five sections and home: independent crop/district
state, calendar boundaries, all 64 weather district selections, crop health for
all three crops, repeated submissions, reset, keyboard and mobile menus, loading,
error/fallback, source linkage, timestamp/month formatting and eight responsive
widths. Targeted screenshots cover 390px and 1440px. Browser fixtures are labelled
engineering test inputs; actual AI/weather evidence is stored separately.

Previews: [assistant mobile](../reports/predeployment-ui/assistant-390.png),
[assistant desktop](../reports/predeployment-ui/assistant-1440.png),
[reset mobile](../reports/predeployment-ui/reset-390.png),
[health mobile](../reports/predeployment-ui/health-390.png),
[health desktop](../reports/predeployment-ui/health-1440.png),
[reference mobile](../reports/predeployment-ui/reference-390.png).

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8772 --no-access-log
```

Keep the existing private `.env` and one worker. Open http://127.0.0.1:8772.

1. Assistant: select district/crop and ask tomorrow's rain question. Check the
   highlighted district, date-only reference, genuine interval times and MET link.
   Tab to reset and activate it with Enter; messages/context clear and input
   receives focus, with crop/district retained.
2. Health: for tomato, Aman and potato select a supported symptom and submit.
   Confirm the result heading is visible below the fixed header and focused.
   Repeat, change symptoms and change crop. Test reduced motion and a failed request.
3. References: inspect each crop's three entries and scientific safety text.
   Use any crop-change button, including the last one. Check crop-selector focus,
   image/source/licence links, central footer credits and modification notices.
4. Visit all five routes and home at 390px/1440px; exercise menu, history, refresh,
   empty crop, independent selections, keyboard focus and error recovery.

```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy .venv/bin/ruff check services ml tests reports/predeployment-ui
rtk proxy .venv/bin/python reports/predeployment-ui/run_browser.py
```

Frontend static checking is TypeScript compilation; no separate ESLint dependency
is installed. Chromium emulation is not physical-device/screen-reader certification.
Agricultural expert review and farmer outcome evidence remain unconfirmed.
Verdict: **ready for the requested independent pre-deployment audit**, with no
unresolved failure in the required checks. Public release still requires that
audit and approval. Device/accessibility and agricultural-review limits above
remain; these engineering checks do not resolve them.
