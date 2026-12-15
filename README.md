# ফসলসাথী · Foshol Sathi

**Weather-aware, AI-assisted crop care for Bangladeshi farmers.**

Foshol Sathi helps growers decide what to check in the field when weather or crop conditions change. Rainfall, heat, and standing water can call for different precautions depending on the crop and growth stage. The app brings district forecasts and source-backed guidance together for **tomato, Aman rice, and potato**.

Team Odyssey · AIBC 2026 · AgriSphere AI · Climate Smart Farming

Open **Live Docs** from the footer or visit `/docs` for the technical overview, live system status, model evaluation and a reproducible Aman rice check. The farmer interface works without an account.

## Core features

| Feature | What it does |
| --- | --- |
| **Weather and crop care** | Select a district, crop, and growth stage. Add field observations if useful. Compare rainfall and temperature ranges across up to three periods. The chart marks partial coverage. Each precaution links to its source. |
| **Bangla assistant** | Type or dictate a question about crop care, soil moisture or forecasts. Review the text before sending and listen to answers where Bangla voices are available. The assistant asks for clarification when the crop, soil condition, or forecast period is uncertain. |
| **Crop health** | Select observations and optionally describe spread, soil and recent irrigation. See whether to monitor, check the field promptly or contact a local agricultural officer. |
| **Regional calendars** | Browse supported crop calendars. Each calendar states its geographic scope and seasonal guidance. |
| **Fertilizer and safe IPM** | Compare BARC soil-test classes in kg of nutrient per hectare, read stage-specific timing and placement, and explore four steps for integrated pest management. An optional district forecast can flag rain before top-dressing or spraying. |
| **Disease reference** | Compare 21 credited photographs across nine educational examples. The app has no photo-upload or image-diagnosis workflow. |

## AI and system architecture

The mobile-friendly React interface and FastAPI backend are served together. The backend validates the crop, growth stage, district, and observations. It applies crop and safety rules before retrieving cards from the versioned knowledge base. When weather is enabled, it validates and caches district forecasts on the server.

```mermaid
flowchart LR
    UI[Bangla React interface] <--> API[FastAPI]
    API --> RULES[Validation and advisory rules]
    RULES --> CARDS[Source-backed knowledge cards]
    API <--> CACHE[District forecast cache]
    CACHE <--> MET[MET Norway]
    CARDS --> ORDER["Optional local reranking or source lookup"]
    ORDER --> API
```

The optional **FLAN-T5 Small** model runs locally on CPU and ranks eligible cards. The displayed text and citations come from those cards. If the model is unavailable or inference times out, the app returns a labeled source-based result. Python keeps standing-water precautions first regardless of model ranking. Normal use requires neither a database nor a hosted model API.

**Stack** · React, TypeScript, Vite, Python 3.12, FastAPI, Uvicorn, Pydantic, PyTorch, Transformers, Docker, pytest, and Playwright.

## Data sources and AI provenance

- **Weather** comes from MET Norway Locationforecast. The app summarizes returned periods, marks partial coverage, and displays provider and retrieval timestamps.
- **Agricultural guidance and calendars** draw on BAMIS and the Bangladesh Department of Agricultural Extension, with additional crop references from university extension services. The [knowledge base](content/knowledge.json) records advisory sources. The [health guidance](content/health_guidance.json) and [fertilizer and IPM guide](content/fertilizer_ipm.json) include references. The [calendar records](content/regional_calendars.json) specify crop and regional coverage.
- **District locations** use approximate [reference coordinates](content/locations.json) with [documented provenance and licensing](content/locations-LICENSE.txt). Forecasts use these reference points.
- **Text model** weights come from Google’s `google/flan-t5-small` checkpoint. The [model lock](content/advisory-model.lock.json) records the upstream revision, Apache-2.0 license, and artifact hashes. The downloader verifies the files.
- **Images** are used for the interface and for education. The [photography credits](apps/web/public/licenses/PHOTOGRAPHY.txt) and [disease image credits](apps/web/public/licenses/DISEASE-IMAGES.txt) list sources, licences and modifications.

## Run locally

Use **Python 3.12**, **uv**, and **Node.js 22 with npm**. Run these commands from the repository root.

```bash
uv sync --locked --extra dev
npm --prefix apps/web ci
npm --prefix apps/web run build
uv run --locked --extra dev python -m services.api.serve
```

Open **http://localhost:8765**. Start with the weather and crop-care form, choose a crop and district, and submit. A fresh checkout can serve source-based guidance with weather disabled. Use one server worker for the process-level safeguards.

- **Enable local AI.** Run `uv run --locked python -m services.api.local_model fetch`, then restart the server in the default `auto` mode. The checkpoint is downloaded explicitly and inference runs offline.
- **Enable live weather.** Create a local `.env` from [`.env.example`](.env.example). After accepting the provider terms, provide a legitimate MET contact and enable the weather settings. Keep `.env` local.

The server and Playwright default to `127.0.0.1:8765`. For frontend development, run `npm --prefix apps/web run dev` alongside the backend. The Vite proxy forwards API, MCP, OpenAPI and health requests to that port. Process variables take precedence over the [local settings allowlist](services/api/environment.py). Proxy trust is configured outside the dotenv file.

## Read-only tools and API

- [Live Docs](http://127.0.0.1:8765/docs) reads `/readyz` and `/api/v1/system-summary`. The Aman button sends one fixed MCP request per click. It displays the returned guidance and sources.
- [Swagger](http://127.0.0.1:8765/api/docs), [ReDoc](http://127.0.0.1:8765/api/redoc) and [OpenAPI](docs/openapi.json) describe the HTTP interface.
- Connect an MCP client to `http://127.0.0.1:8765/mcp` using Streamable HTTP or start stdio from the repository root with `uv run --locked python -m services.mcp.server`.
- Six tools cover district weather, climate advice, crop-health triage, regional calendars, fertilizer and IPM, and disease references. Read `foshol://knowledge/sources` for citations and `foshol://registry/crops-and-districts` for supported inputs.
- The HTTP endpoint shares the advisory quota of 10 requests per client and 30 per worker per minute. Incoming MCP messages are limited to 64 KiB. Tools return structured data with `diagnosis: null` and `prescription_issued: false`.

## Testing and validation

```bash
uv run --locked --extra dev python -m pytest -q
uv run --locked --extra dev ruff check services ml tests scripts
npm --prefix apps/web run build
```

The test suite covers advisory safety, forecast windows and caching, request validation, and model fallback. For a browser smoke test, start a fresh local server with `ADVISORY_AI_MODE=lookup` and `WEATHER_ENABLED=false`. Run this check with Google Chrome installed.

```bash
TEST_BASE_URL=http://localhost:8765 npm --prefix apps/web run test:e2e -- workflow.spec.ts --project mobile
```

The browser cases exercise the crop-care form, forecast display, and network-error recovery. Use a fresh quota window for each browser project. The tests use fixtures where needed, so validation does not require live weather or research datasets.

## Privacy and limitations

- Voice input is optional. Depending on browser and device settings, speech recognition may send audio to a browser provider. Use typing to avoid that processing. The app receives submitted text and limited conversation context. Avoid entering personal details.
- Symptoms support triage only. [External image evaluation](docs/PHASE3_FIELD_RESULTS.md) and the [transfer experiment](docs/PHASE86_DELIVERY.md) found unsafe errors. Photo uploads and diagnosis stay disabled.
- BARC nutrient ranges are general references. Confirm rates with a soil test and local extension officer. Fertilizer cannot cure infections. Excess urea can worsen fungal sheath blight and bacterial leaf blight in rice. The guide issues no pesticide brands or chemical doses.
- A district forecast is an estimate for a reference point. Verify actual field conditions before acting.
- Calendars cover specific crops and regions. Individual planting and harvest dates depend on local field conditions. Aman guidance applies to Aman rice.
- The assistant handles supported Bangla question forms and provides conditional precautions. Consult a local agricultural officer for diagnosis, treatment, and chemical dosing.
- Independent agronomic and Bangla-language review and field usability testing remain pending. The project has not established predictive accuracy at the farm level, yield improvements, or a measured benefit from AI reranking.

## Team Odyssey

Foshol Sathi was built by **Team Odyssey** as a Bangla-first prototype for accessible, evidence-based crop care.
