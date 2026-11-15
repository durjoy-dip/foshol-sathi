# Phase 8.5 corrective patch — water management and conversation

## Root causes confirmed before patch

1. The exact potato question already matched `waterlogging`. The crop-specific
   retrieval returned only `potato-moisture`: the rain record was weather-gated,
   and no independently applicable potato standing-water precaution existed.
   Ranking priority also named only tomato's `drainage` record. Other phrasings
   such as water being trapped or standing with “জল” were incompletely recognized.
2. Soil extraction matched only a few exact phrases. More seriously, any `?`
   anywhere in a message reset a newly extracted observation. Therefore the
   separate question “কী করব?” erased the preceding dry-soil statement. The same
   generic cards were then returned and the wet/dry clarification repeated.

## Changes

- `services/api/observations.py`: clause-aware Bangla statement extraction with
  Unicode/punctuation normalization. Handles শুকনো/শুকনা/শুষ্ক/শুস্ক/শুকিয়ে and
  ভেজা/ভিজা/ভিজে variants. A later question does not invalidate a prior statement.
  Negated, hypothetical, contradictory or uncertain soil descriptions stay unknown.
  Elliptical replies use only a matching crop/district irrigation context.
- `services/api/assistant.py`: broader standing-water intent recognition, scoped
  structured observation use, relevant follow-up topic retention and crop-specific
  safety priority after model ranking. Dry/wet replies are acknowledged and no
  already-answered wet/dry question is repeated. Tomato dry replies select the
  existing conditional soil-directed-watering precaution rather than repeating
  the entire generic opening list. Aman/potato retain their own water guidance.
- `content/knowledge.json`: one narrow potato standing-water record, sourced to
  [University of Minnesota Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-potatoes).
  Its well-drained-soil section supports checking drainage; no dates, amounts,
  pesticides or disease conclusions are transferred. Human review is pending.
- `services/api/crop_advisory.py`: the new record requires either a standing-water
  observation or a waterlogging question. It is not triggered by a dry forecast
  alone. It also takes priority in the existing main/health workflow when standing
  water is reported. Aman never inherits potato/tomato drainage instructions.

No frontend redesign, new dependency, schema/TypeScript contract change, weather
adapter change, classifier execution, deployment, commit or push. Local inference
limits, privacy, source linkage and deterministic fallback are preserved.

## Actual verification

The baseline 150 Python tests passed. The 53 newly defined regressions initially
produced 40 failures and 13 passes, reproducing the problems before the fix.
After the patch:

- **203 Python tests pass**, including all 53 corrective regressions.
- **43 browser checks pass**: all existing desktop/mobile suites plus the new
  correction suite, with separate lookup-mode checks. Exact dry/wet/potato cases
  were exercised with actual pinned local AI and deterministic fallback.
- Production frontend build and Ruff pass. Runtime OpenAPI still exactly matches
  the existing exported schema.
- **33 historical evidence files/manifests**, including Phase 8.5 reports, retain
  their pre-patch SHA-256 hashes. New evidence is only in
  `reports/phase85-corrective/`.

Coverage includes all three crops, dry and wet follow-ups, standing/trapped water,
Bangla and ASCII punctuation, full-width question marks, spelling variants,
negation/uncertainty, crop/district context isolation, timeout fallback and source
linkage. Tests are engineering checks, not agricultural expert validation. The
phrase parser remains bounded and cannot understand every Bangla reformulation.

## Exact manual retest

Use a fresh backend process so an older in-memory Python module is not tested.
From `/home/spidey/foshol-sathi`:

```bash
rtk proxy npm --prefix apps/web run build
rtk proxy .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8766 --no-access-log
```

Open **http://127.0.0.1:8766/#/assistant**. Existing ignored MET configuration is
retained. Do not terminate unrelated application processes; 8766 is the isolated
port used for this corrective verification.

1. Choose Dhaka and **আলু**; leave stage “জানি না”. Ask
   **“আলুর জমিতে পানি জমে থাকলে কী করব?”**. Expect the first card
   **“আলুর জমির জমে থাকা পানির নিষ্কাশন দেখুন”**, a Minnesota Extension source,
   conditional standing-water wording and no generic irrigation clarification.
2. Change crop to **টমেটো** (history should clear). Ask
   **“টমেটো গাছে কখন পানি দেব?”**. Expect the wet/dry question.
   Reply **“মাটি এখন শুকনো। কী করব?”**. Expect dry-soil acknowledgement,
   conditional soil-directed watering guidance and no repeated moisture question.
3. In the same conversation, reply **“মাটি এখন ভিজা, কি করবো?”**.
   Expect wet-soil acknowledgement replacing the earlier dry observation, with
   no repeated moisture question and no fixed irrigation schedule.
4. Repeat with **“মাটিটা একদম শুষ্ক। কী করব？”**. A standalone
   **“মাটি কি শুকনো?”** or **“মাটি শুকনো থাকলে কী করব?”** must not establish
   that the soil is dry.
5. Change to **আমন ধান**, ask **“সেচ কখন দেব?”**. Expect fresh clarification,
   not carried-over tomato moisture. Ask **“জমিতে পানি আটকে আছে। কী করবো?”**.
   Expect Aman-specific field-water guidance, not a blanket instruction to drain
   all rice-field water. Repeat crop switching to potato to check isolation.

For explicit fallback, stop only your own server with Ctrl+C and restart:

```bash
rtk proxy env ADVISORY_AI_MODE=lookup .venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8766 --no-access-log
```

Repeat steps 1–3. The response should show source lookup rather than actual AI,
while retaining the same safe observation handling and source-backed actions.

Automated reproduction:
```bash
rtk proxy .venv/bin/python -m pytest -q
rtk proxy npm --prefix apps/web run build
# Stop your own server on 8766 first; manages fresh processes to respect rate limits:
rtk proxy .venv/bin/python reports/phase85-corrective/run_browser.py
```

Do not rerun historical verification scripts to test this correction: they overwrite
historical reports. The new browser runner writes only corrective evidence.
