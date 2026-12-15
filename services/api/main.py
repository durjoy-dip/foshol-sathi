import asyncio
import json
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from services.api import VERSION
from services.api.admission import (
    BODY_LIMIT,
    AdvisoryAdmission,
    azure_ingress_enabled,
    request_error,
)
from services.api.advisory import load_knowledge
from services.api.climate import climate_advisory
from services.api.environment import load_local_env
from services.api.field_reference import (
    HealthOption,
    HealthRequest,
    HealthResult,
    health_options,
    health_response,
    regional_calendar,
)
from services.api.frontend import verify_frontend
from services.api.inputs_guide import (
    GuideOptions,
    GuideRequest,
    GuideResult,
    guide_options,
    inputs_guide,
)
from services.api.registry import CROPS, CropId, CropRegistryEntry
from services.api.schemas import DISTRICTS, SYMPTOMS, Input, Result
from services.api.system_summary import SystemSummary, system_summary
from services.mcp.server import http_transport

ROOT = Path(__file__).resolve().parents[2]
load_local_env()
ANALYZE_TIMEOUT = 22
READY_CHECK_TTL = 5
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(self)",
}


class SecurityHeaders:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def send_with_headers(message: Message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(SECURITY_HEADERS)
            await send(message)

        await self.app(scope, receive, send_with_headers)


@dataclass
class Settings:
    ollama_model: str = ""
    ollama_url: str = "http://127.0.0.1:11434"
    origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
    weather_enabled: bool = False
    local_ai: bool = False
    azure_ingress: bool = False

    @classmethod
    def from_env(cls):
        url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        parsed = urlparse(url)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("OLLAMA_URL must be a local HTTP origin")
        model = os.getenv("OLLAMA_MODEL", "").strip()
        if len(model) > 128:
            raise ValueError("Invalid model setting")
        origins = tuple(
            x.strip()
            for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(
                ","
            )
            if x.strip()
        )
        if "*" in origins:
            raise ValueError("Use explicit CORS origins")
        mode = os.getenv("ADVISORY_AI_MODE", "auto")
        if mode not in {"auto", "lookup"}:
            raise ValueError("ADVISORY_AI_MODE must be auto or lookup")
        if mode == "lookup":
            model = ""
        return cls(
            model,
            url,
            origins,
            os.getenv("WEATHER_ENABLED") == "true"
            and os.getenv("MET_TERMS_ACCEPTED") == "true"
            and bool(os.getenv("MET_CONTACT", "").strip()),
            mode == "auto" and not model,
            azure_ingress_enabled(),
        )


def create_app(settings=None):
    settings = settings or Settings.from_env()
    kb = load_knowledge()

    def ai_configured():
        from services.api.local_model import available

        return bool(settings.ollama_model) or (settings.local_ai and available())

    @asynccontextmanager
    async def lifespan(app):
        yield

    app = FastAPI(
        title="Foshol Sathi advisory",
        version=VERSION,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect",
    )
    app.add_middleware(AdvisoryAdmission, azure_ingress=settings.azure_ingress)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "MCP-Protocol-Version"],
        allow_credentials=False,
    )
    app.add_middleware(SecurityHeaders)

    # Starlette handles uncaught errors outside user middleware.
    @app.exception_handler(Exception)
    async def server_error(request, exc):
        return request_error(500, "unavailable", SECURITY_HEADERS)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        if exc.detail == "Too many files. Maximum number of files is 0.":
            return request_error(415, "uploads_disabled")
        return request_error(
            exc.status_code,
            exc.detail if isinstance(exc.detail, str) else "invalid_input",
            exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return request_error(422, "invalid_input")

    @app.get("/api/v1/system-summary")
    async def summary() -> SystemSummary:
        return system_summary(kb, ai_configured(), settings.weather_enabled)

    @app.get("/mcp", include_in_schema=False)
    @app.post(
        "/mcp",
        summary="Read-only MCP JSON-RPC",
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {"type": "object"},
                        "example": {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                    }
                },
            }
        },
    )
    async def mcp(request: Request):
        return await http_transport(request, settings)

    @app.get("/api/v1/inputs/options")
    async def input_options(crop: CropId) -> GuideOptions:
        return guide_options(crop)

    @app.post("/api/v1/inputs/guide")
    async def input_guide(data: GuideRequest) -> GuideResult:
        return await inputs_guide(data, settings)

    @app.get("/api/v1/crop-health/options", response_model=dict[str, list[HealthOption]])
    async def field_options(crop: CropId, growth_stage: str = "unknown"):
        try:
            return {"symptoms": health_options(crop, growth_stage)}
        except ValueError:
            raise HTTPException(status_code=422, detail="Unsupported growth stage")

    @app.post("/api/v1/crop-health", response_model=HealthResult)
    async def field_health(data: HealthRequest):
        return health_response(data)

    @app.get("/api/v1/regional-calendar/{crop}")
    async def field_calendar(crop: CropId, district_id: str):
        try:
            return regional_calendar(crop, district_id)
        except ValueError:
            raise HTTPException(status_code=422, detail="Unsupported district")

    @app.get("/healthz")
    async def health():
        return {"status": "ok"}

    ready_body = None
    ready_checked_until = 0.0

    @app.get("/readyz", responses={503: {"description": "Required release artifacts unavailable"}})
    async def ready():
        nonlocal ready_body, ready_checked_until
        if not settings.azure_ingress or monotonic() >= ready_checked_until:
            try:
                load_knowledge()
                if not assets_mounted or not licenses_mounted:
                    raise OSError("Frontend mount unavailable")
                verify_frontend(dist)
                ready_body = {
                    "status": "ready",
                    "fallback": "source_lookup",
                    "ai_configured": ai_configured(),
                }
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                ready_body = None
            ready_checked_until = monotonic() + READY_CHECK_TTL
        return ready_body if ready_body is not None else request_error(503, "unavailable")

    @app.get("/api/v1/crops", response_model=list[CropRegistryEntry])
    async def crops():
        return list(CROPS.values())

    @app.get("/api/v1/calendar/{crop}", response_model=CropRegistryEntry)
    async def calendar(crop: CropId):
        return CROPS[crop]

    @app.get("/api/v1/options")
    async def options():
        return {
            "crop": {"id": "tomato", "label_bn": "টমেটো"},
            "crops": list(CROPS.values()),
            "symptoms": [{"id": k, "label_bn": v} for k, v in SYMPTOMS.items()],
            "districts": [{"id": k, "label_bn": v[0]} for k, v in DISTRICTS.items()],
            "photo_analysis": "disabled",
            "ai_configured": ai_configured(),
            "weather_enabled": settings.weather_enabled,
            "knowledge_review": kb["review_status"],
        }

    from services.api.assistant import ChatInput, ChatResult, answer

    @app.post("/api/v1/assistant", response_model=ChatResult)
    async def assistant(data: ChatInput):
        try:
            async with asyncio.timeout(18):
                return await answer(data, settings)
        except (TimeoutError, OSError, ValueError, KeyError):
            raise HTTPException(503, "unavailable") from None

    @app.post(
        "/api/v1/analyze",
        response_model=Result,
        responses={415: {"description": "File and photo uploads are disabled"}},
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "required": ["crop", "district_id"],
                            "properties": {
                                "crop": {"type": "string", "enum": list(CROPS)},
                                "symptoms": {
                                    "type": "string",
                                    "description": "Optional JSON array of observation IDs; defaults to []",
                                },
                                "district_id": {"type": "string"},
                                "growth_stage": {"type": "string", "default": "unknown"},
                            },
                            "additionalProperties": False,
                        }
                    }
                },
            }
        },
    )
    async def analyze(request: Request):
        try:
            async with request.form(max_files=0, max_fields=8, max_part_size=BODY_LIMIT) as form:
                if "image" in form:
                    raise HTTPException(415, "uploads_disabled")
                if set(form) - {"crop", "symptoms", "district_id", "growth_stage"}:
                    raise HTTPException(422, "invalid_input")
                if any(len(form.getlist(k)) > 1 for k in form):
                    raise HTTPException(422, "invalid_input")
                raw_symptoms = form.get("symptoms", "[]")
                if not isinstance(raw_symptoms, str) or len(raw_symptoms) > 512:
                    raise HTTPException(422, "invalid_input")
                data = Input(
                    crop=form.get("crop"),
                    growth_stage=form.get("growth_stage", "unknown"),
                    symptoms=json.loads(raw_symptoms),
                    district_id=form.get("district_id") or None,
                )
        except (ValidationError, ValueError, TypeError):
            raise HTTPException(422, "invalid_input") from None
        try:
            async with asyncio.timeout(ANALYZE_TIMEOUT):
                return await climate_advisory(data, settings)
        except (TimeoutError, OSError, ValueError, KeyError):
            raise HTTPException(503, "unavailable") from None

    dist = ROOT / "apps" / "web" / "dist"
    assets_mounted = (dist / "assets").is_dir()
    licenses_mounted = (dist / "licenses").is_dir()
    if assets_mounted:
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    if licenses_mounted:
        app.mount("/licenses", StaticFiles(directory=dist / "licenses"), name="licenses")

    @app.get("/docs", include_in_schema=False)
    @app.get("/", include_in_schema=False)
    async def index():
        if (dist / "index.html").is_file():
            return FileResponse(dist / "index.html")
        return request_error(503, "unavailable")

    return app


app = create_app()
