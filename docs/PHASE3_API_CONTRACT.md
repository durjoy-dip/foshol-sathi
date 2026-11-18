# Phase 4 implementation contract — advisory-first photo workflow

**Historical specification.** The current public API rejects file uploads.
See the [current OpenAPI document](openapi.json) and [serving instructions](../README.md).

Historical Phase 3 specification. The latest user scope makes photos optional
supporting context and prohibits meaningless classifier inference. The implemented
Phase 4 interface therefore validates photos without analyzing them, and uses a
separate verified local text model for grounded advice ordering. Current run/API
instructions: [Phase 4 delivery](PHASE4_DELIVERY.md) and docs/openapi.json. The
negative field evidence and empty diagnostic release allowlist remain unchanged.

Evidence basis: PHASE3_FIELD_RESULTS.md. **Diagnostic release allowlist is empty.**
This contract is a specification, not an implemented web/API service.

## Single user story

A Bangla-speaking tomato farmer selects tomato and an optional district, uploads
one photo, receives an honest uncertainty result from an actually executed model,
reads conservative cited crop-health precautions and knows to seek local extension
help. Never expose an unsupported diagnosis, health guarantee or score percentage.

Use React + TypeScript/Vite, one FastAPI process serving its built assets and
inference. No database, account, history, agents, RAG, training or runtime LLM.
Weather is disabled by default until the core flow is stable and terms reviewed.

## HTTP interface

`POST /api/v1/analyze`: multipart form, exactly one `image`, `crop="tomato"`, and
optional allowlisted `district_id`. Accept JPEG/PNG/single-frame WebP ≤5 MiB;
total streamed request ≤6 MiB; ≤12 MP and short edge ≥256. Apply EXIF orientation,
RGB conversion and metadata removal with the existing decoder. Reject unsupported
inputs explicitly. Do not silently upscale/downscale or change limits to fit a
dataset. District IDs map to reviewed coarse locations; no precise GPS.

Illustrative successful response (shape only, no fabricated measured timing):

```json
{
  "request_id": "opaque-uuid",
  "analysis_mode": "advisory_only",
  "status": "unknown",
  "finding": null,
  "reason_codes": ["model_uncertain"],
  "message_bn": "ছবি থেকে রোগটি নির্ভরযোগ্যভাবে শনাক্ত করা যায়নি।",
  "next_steps_bn": [
    "দিনের আলোতে একটি পাতার পরিষ্কার ছবি তুলুন।",
    "সমস্যা বাড়লে স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার পরামর্শ নিন।"
  ],
  "advice": [],
  "sources": [],
  "weather": {"status": "disabled", "note_bn": null},
  "model": {
    "id": "neghani/plantvillage-resnet18",
    "revision": "e5c713fe76c83137b315696ba4659e3fc6078385"
  },
  "policy_version": "phase3-advisory-v1"
}
```

Production `advice` must contain short human-reviewed general precautions with
source IDs: `{ "text_bn": "...", "source_ids": ["..."] }`. `sources` entries
contain `id`, `title`, `url`, `reviewed_on` (an ISO date after actual review).
Do not seed fake citations or populate empty examples as “sourced guidance”.
Sources already verified in earlier research include Maryland Extension's
https://extension.umd.edu/resource/bacterial-diseases-tomato and DAE/BAMIS
https://www.bamis.gov.bd/crops/view/13. Review individual sentences again before
shipping Bangla paraphrases. Do not copy doses, chemicals, photos or full articles.
Use generic/conditional precautions, not disease-specific instructions inferred
from the failed classifier. Retake instructions are UX guidance, not diagnosis.

Semantic rules:

- For every valid photograph, execute the pinned ResNet locally; keep raw outputs
  internal and return unknown with finding=null under the empty release allowlist.
  The smaller model is an operational choice, not a field-accuracy selection.
- Explain that this prototype cannot reliably identify local disease. Genuine
  model execution and measured limitations must be disclosed in the demo. Do not
  imply the invariant unknown response is successful disease detection.
- Do not use ResNet's non-tomato labels as proof the upload is another crop;
  this screen found that gate unreliable on tomato-labelled images.
- Never import ConvNeXt's failed healthy-appearance research rule into the app.
- Model loading/inference failure is HTTP 503, not a normal uncertainty result.
  The frontend must not claim “AI analysis completed” if no model ran.
- 400/422 malformed input/invalid dimensions, 413 byte limit, 415 unsupported
  format, 429 capacity/rate limit. Error shape:
  `{ "request_id": "...", "error": { "code": "...", "message_bn": "..." } }`.
- `GET /healthz` checks process liveness; `GET /readyz` returns 503 unless pinned
  artifacts pass verification and the model is loaded. `GET /api/v1/options`
  exposes the sole crop and approved district choices.
- Optional weather uses available/unavailable/disabled with a fetched timestamp
  when available. Weather cannot strengthen a diagnosis or block image results.

## Security and execution

One Uvicorn worker, one verified model, bounded inference semaphore, CPU inference
outside the async loop. Keep byte limits ahead of unbounded multipart parsing.
Do not accept remote image URLs, arbitrary paths, model IDs, or client secrets.
Transient memory/private temp files only, cleanup on all paths. No photo/EXIF/
filename logging or training reuse. Same-origin HTTPS deployment, explicit dev
CORS origin. Keep the model and knowledge lookup independently testable.

Preserve calibration/smoke evidence and never run app tuning on the reserved 563
images. Use consented developer photos or clearly labelled licensed smoke examples
for UI integration; disclose that those examples are already evaluated samples.

## Exact next milestone: local integrated vertical slice

**November 15–16:** implement and test the following bounded task. Aim to freeze
features by November 18, record and submit on November 19, and reserve November 20
for confirmed portal corrections. Exact submission time remains unverified.

```text
Implement the advisory-first Foshol Sathi vertical slice using
docs/PHASE3_FIELD_RESULTS.md and docs/PHASE3_API_CONTRACT.md as requirements.
Read applicable RTK/repository instructions and preserve the existing CPU harness.

Build React + TypeScript/Vite and a small FastAPI service serving the production
frontend assets. Follow this document's HTTP contract exactly. Load only the
pinned existing ResNet via ml.inference.Classifier. Run real inference on every
valid upload, return unknown/finding=null, and keep all diagnostic outputs disabled.
An actual model failure must return 503. Never expose model scores or raw crop
guesses as diagnoses or crop confirmation. Add reviewed source-backed general
Bangla advice and retake/expert-referral guidance; keep pesticide/dose advice out.

Implement the secure streaming upload limits, safe decode, transient cleanup,
readiness/liveness, one-model concurrency control and Bangla mobile states.
Use a simple district/skip control; keep weather disabled for this milestone.
No database, account, agent, RAG, runtime LLM, training or deployment.

Verify real photo upload -> actual model -> unknown -> cited Bangla next steps
in the local browser. Test invalid/oversized uploads, model unavailable, busy
capacity, cleanup and mobile accessibility. Keep fixtures explicitly labelled;
never substitute fixture inference in the running application. Generate TS
response types from OpenAPI and check for drift. Run all existing tests plus
targeted API/browser checks. Document exact launch/build commands and limitations.

Do not infer, visually inspect for model debugging, or tune on reserved final
images. Preserve all field reports/manifests unchanged. Do not commit, push,
purchase hosting or deploy. Stop after the reproducible local vertical slice.
```

Competition framing: demonstrate genuine ML integration, measured failure and
responsible abstention, Bangla accessibility and a credible validation roadmap.
The fixed advice table/weather API is not an additional learned AI capability.
This limited prototype may score lower on disease-detection innovation; say so
honestly rather than adding an untested diagnosis generator before the deadline.
