# ফসলসাথী · Foshol Sathi

**Weather-aware, AI-assisted crop care for Bangladeshi farmers.**

Foshol Sathi helps growers decide what to check in the field when weather or crop conditions change. Rainfall, heat, and standing water can call for different precautions depending on the crop and growth stage. The app brings district forecasts and source-backed guidance together for **tomato, Aman rice, and potato**.

Team Odyssey · AIBC 2026 · AgriSphere AI · Climate Smart Farming

Open **Live Docs** from the footer or visit `/docs` for the technical overview, live system status, model evaluation and a reproducible Aman rice check. The farmer interface works without an account. Each feature starts with blank crop and district fields. You can reuse a previous selection with one tap. Reloading the page clears it. On devices with a Bangla voice, you can listen to assistant answers and weather, health, fertilizer and IPM guidance.

## Core features

| Feature | What it does |
| --- | --- |
| **Weather and crop care** | Select a district, crop, and growth stage. Add field observations if useful. Compare rainfall and temperature ranges across up to three periods. The chart marks partial coverage. Each precaution links to its source. |
| **Bangla assistant** | Type or dictate a question about crop care, soil moisture or forecasts. Review the text before sending and listen to answers where Bangla voices are available. The assistant asks for clarification when the crop, soil condition, or forecast period is uncertain. |
| **Crop health** | Select observations and optionally describe spread, soil and recent irrigation. See whether to monitor, check the field promptly or contact a local agricultural officer. |
| **Regional calendars** | Browse supported crop calendars. Each calendar states its geographic scope and seasonal guidance. |
| **Fertilizer and safe IPM** | Compare BARC soil-test classes in kg of nutrient per hectare, see stage-specific timing and placement diagrams, and explore four steps for integrated pest management. An optional district forecast can flag rain before top-dressing or spraying. |
| **Disease reference** | Enlarge and compare 21 credited photographs across nine educational examples. The app has no photo-upload or image-diagnosis workflow. |

## AI and system architecture

The mobile-friendly React interface, Live Docs portal, FastAPI backend, and read-only MCP server run in a single-worker process with zero database or hosted LLM API dependency. Incoming write and MCP requests pass through pre-routing ASGI admission and security-header middleware (`64 KiB` body cap, rate limits, `max_files=0` upload blocking) before validation, crop/safety rules, cached weather retrieval, and source-grounded selection.

```mermaid
flowchart LR
    UI["Bangla React SPA (6 farmer views + Live /docs)"] <--> MW["ASGI Admission and Security Headers (64 KiB cap, quotas, max_files=0)"]
    MCP["MCP Clients (stdio and POST /mcp, 6 tools, 2 resources)"] <--> MW
    MW <--> API["FastAPI and Shared Orchestration"]
    API --> RULES["Validation, Spoken-Bangla Grammar and Crop / Triage / IPM Rules"]
    RULES --> KB["Versioned JSON Registries (knowledge, health, BARC/IPM, calendars, gallery)"]
    API <--> CACHE["Persistent District Forecast Cache"]
    CACHE <--> MET["MET Norway Locationforecast 2.0"]
    KB --> ORDER["Local CPU FLAN-T5 Small Reranker or Deterministic Source Lookup"]
    ORDER --> SAFETY["Deterministic Safety Priority (drainage first, diagnosis: null, no dosing)"]
    SAFETY --> API
```

The optional **FLAN-T5 Small** model runs locally on CPU (bounded by a single inference slot and timeout) to rank multi-card precautions. Displayed Bangla text and citations always come verbatim from curated JSON records. If the model is unavailable, busy, or skipped for single-card lookup, the app returns a labeled source-based result. Deterministic Python rules always keep standing-water precautions first regardless of model ranking.

**Stack** · React 19, TypeScript, Vite, Web Speech API (`bn-BD`), Python 3.12, FastAPI, Uvicorn, Pydantic, MCP (JSON-RPC 2.0), PyTorch (CPU), Hugging Face Transformers, Docker, Azure Bicep, pytest, and Playwright.

## Repository structure

| Path | Contents |
| --- | --- |
| `apps/web/` | Bangla-first React + TypeScript SPA, inline SVG charts, voice hook, Live `/docs`, photography licenses, and Playwright E2E specs. |
| `services/api/` | FastAPI endpoints, ASGI admission/security middleware, spoken-Bangla intent grammar, crop/triage/BARC-IPM engines, MET Norway proxy, and local FLAN-T5 loader. |
| `services/mcp/` | Read-only Model Context Protocol server (`stdio` and Streamable HTTP `POST /mcp`) sharing the verified API orchestration. |
| `content/` | Versioned JSON registries for precautions, crop-health triage, BARC 2024 fertilizer & IPM, regional calendars, 64 districts, 21 disease photos, and model lock hashes. |
| `ml/` | Offline research-only vision feasibility and transfer-learning evaluation tools (excluded from farmer API). |
| `deploy/` & `Dockerfile` | Digest-pinned multi-stage CPU container build, Azure Container Apps Bicep template, and staged digest-verified release script. |
| `tests/` & `docs/` | 824 pytest unit/integration tests, OpenAPI contract, feasibility studies, and phase delivery audit records. |

## Data sources and AI provenance

- **Weather** comes from MET Norway Locationforecast. The app summarizes returned periods, marks partial coverage, and displays provider and retrieval timestamps.
- **Agricultural guidance, fertilizer references, and calendars** draw on BAMIS, the Bangladesh Department of Agricultural Extension (DAE), the **BARC Fertilizer Recommendation Guide 2024**, Bangladesh's **National IPM Policy**, **AIS (16123)**, and university extension services. The [knowledge base](content/knowledge.json), [health guidance](content/health_guidance.json), [fertilizer and IPM guide](content/fertilizer_ipm.json), and [calendar records](content/regional_calendars.json) record sources, applicability, and geographic scope.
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

The suite includes **824 pytest** unit/integration checks covering advisory safety, spoken-Bangla normalization, contextual triage, BARC/IPM validation, forecast windows and caching, MCP (`stdio` and HTTP), security headers, and model fallback—plus **260 Playwright browser checks** (130 desktop + 130 mobile across 16 specs). For a browser smoke test, start a fresh local server with `ADVISORY_AI_MODE=lookup` and `WEATHER_ENABLED=false`. Run this check with Google Chrome installed.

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
