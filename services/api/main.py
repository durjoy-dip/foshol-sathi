import asyncio
import io
import json
import os
import tempfile
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from pydantic import ValidationError
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartException

from ml.common import decode
from services.api.advisory import advise, load_knowledge
from services.api.field_reference import (
    HealthRequest,
    health_options,
    health_response,
    regional_calendar,
)
from services.api.registry import CROPS, CropId, CropRegistryEntry
from services.api.schemas import DISTRICTS, SYMPTOMS, ImageStatus, Input, Result, Weather

ROOT = Path(__file__).resolve().parents[2]
# Small dotenv subset; no dependency or execution of configuration as code.
for line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").is_file() else []:
    key, sep, value = line.strip().partition("=")
    if sep and key in {"MET_CONTACT", "MET_TERMS_ACCEPTED", "WEATHER_ENABLED", "ADVISORY_AI_MODE"}:
        os.environ.setdefault(key, value.strip().strip('"').strip("'"))
BODY_LIMIT = 6 * 1024**2


@dataclass
class Settings:
    ollama_model: str = ""
    ollama_url: str = "http://127.0.0.1:11434"
    origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
    weather_enabled: bool = False
    local_ai: bool = False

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
        )


class BodyTooLarge(MultiPartException):
    pass


class UploadLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        try:
            length = int(headers.get(b"content-length", b"0"))
            if length < 0:
                raise ValueError()
        except ValueError:
            return await JSONResponse(
                {
                    "request_id": str(uuid.uuid4()),
                    "error": {"code": "invalid_length", "message_bn": "অনুরোধটি সঠিক নয়।"},
                },
                400,
            )(scope, receive, send)
        if length > BODY_LIMIT:
            return await JSONResponse(
                {
                    "request_id": str(uuid.uuid4()),
                    "error": {
                        "code": "too_large",
                        "message_bn": "ছবিটি বড়। ৫ MB-এর মধ্যে একটি ছবি দিন।",
                    },
                },
                413,
            )(scope, receive, send)
        count = 0

        async def bounded_receive():
            nonlocal count
            message = await receive()
            count += len(message.get("body", b""))
            if count > BODY_LIMIT:
                # MultiPartParser closes its temporary files on this exception.
                raise BodyTooLarge("too_large")
            return message

        return await self.app(scope, bounded_receive, send)


def validate_photo(payload):
    if not payload:
        raise HTTPException(422, "empty_photo")
    if len(payload) > 5 * 1024**2:
        raise HTTPException(413, "too_large")
    try:
        # Detect the actual type, never trust the filename or browser MIME.
        with Image.open(io.BytesIO(payload)) as header:
            if header.format not in {"JPEG", "PNG", "WEBP"} or getattr(header, "n_frames", 1) != 1:
                raise HTTPException(415, "unsupported_image")
        with tempfile.NamedTemporaryFile(prefix="foshol-", suffix=".image") as tmp:
            tmp.write(payload)
            tmp.flush()
            with decode(Path(tmp.name)):
                pass
    except HTTPException:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise HTTPException(422, "invalid_image") from None


def create_app(settings=None):
    settings = settings or Settings.from_env()
    kb = load_knowledge()

    def ai_configured():
        from services.api.local_model import available

        return bool(settings.ollama_model) or (settings.local_ai and available())

    @asynccontextmanager
    async def lifespan(app):
        yield

    app = FastAPI(title="Foshol Sathi advisory", version="0.4.0", lifespan=lifespan)
    app.add_middleware(UploadLimit)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        allow_credentials=False,
    )
    app.state.slots = asyncio.Semaphore(2)
    rates = defaultdict(deque)

    @app.exception_handler(BodyTooLarge)
    async def oversized(request, exc):
        return error(413, "too_large")

    def error(status, code):
        messages = {
            "too_large": "ছবিটি বড়। ৫ MB-এর মধ্যে একটি ছবি দিন।",
            "unsupported_image": "JPG, PNG বা এক ফ্রেমের WebP ছবি দিন।",
            "invalid_image": "ছবিটি পড়া যায়নি বা মাপ গ্রহণযোগ্য নয়। অন্য একটি ছবি দিন।",
            "busy": "এখন সেবা ব্যস্ত। একটু পরে আবার চেষ্টা করুন।",
            "unavailable": "পরামর্শ সেবা পাওয়া যাচ্ছে না। একটু পরে চেষ্টা করুন।",
        }
        return JSONResponse(
            {
                "request_id": str(uuid.uuid4()),
                "error": {
                    "code": code,
                    "message_bn": messages.get(
                        code, "তথ্যগুলো যাচাই করুন। সমর্থিত ফসল, জেলা ও বৃদ্ধির ধাপ বেছে নিন; পর্যবেক্ষণ ঐচ্ছিক।"
                    ),
                },
            },
            status,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        if exc.detail == "too_large":
            return error(413, "too_large")
        return error(
            exc.status_code, exc.detail if isinstance(exc.detail, str) else "invalid_input"
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return error(422, "invalid_input")


    @app.get("/api/v1/crop-health/options")
    async def field_options(crop: CropId, growth_stage: str = "unknown"):
        try:
            return {"symptoms": health_options(crop, growth_stage)}
        except ValueError:
            raise HTTPException(status_code=422, detail="Unsupported growth stage")

    @app.post("/api/v1/crop-health")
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

    @app.get("/readyz")
    async def ready():
        try:
            load_knowledge()
        except (OSError, ValueError, KeyError):
            return error(503, "unavailable")
        return {
            "status": "ready",
            "fallback": "source_lookup",
            "ai_configured": ai_configured(),
        }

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
            "photo_analysis": "validation_only",
            "ai_configured": ai_configured(),
            "weather_enabled": settings.weather_enabled,
            "knowledge_review": kb["review_status"],
        }

    from services.api.assistant import ChatInput, ChatResult, answer

    @app.post("/api/v1/assistant", response_model=ChatResult)
    async def assistant(request: Request, data: ChatInput):
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        for key in list(rates):
            while rates[key] and rates[key][0] < now - 60:
                rates[key].popleft()
            if not rates[key]:
                del rates[key]
        if (
            (len(rates) >= 1000 and ip not in rates)
            or len(rates[ip]) >= 10
            or app.state.slots.locked()
        ):
            raise HTTPException(429, "busy")
        rates[ip].append(now)
        async with app.state.slots:
            try:
                async with asyncio.timeout(18):
                    return await answer(data, settings)
            except (TimeoutError, OSError, ValueError, KeyError):
                raise HTTPException(503, "unavailable") from None

    @app.post(
        "/api/v1/analyze",
        response_model=Result,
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
                                "image": {"type": "string", "format": "binary"},
                            },
                            "additionalProperties": False,
                        }
                    }
                },
            }
        },
    )
    async def analyze(request: Request):
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        for key in list(rates):
            while rates[key] and rates[key][0] < now - 60:
                rates[key].popleft()
            if not rates[key]:
                del rates[key]
        if len(rates) >= 1000 and ip not in rates:
            raise HTTPException(429, "busy")
        if len(rates[ip]) >= 10 or app.state.slots.locked():
            raise HTTPException(429, "busy")
        rates[ip].append(now)
        async with app.state.slots:
            try:
                async with request.form(
                    max_files=1, max_fields=8, max_part_size=BODY_LIMIT
                ) as form:
                    if set(form) - {"crop", "symptoms", "district_id", "image", "growth_stage"}:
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
                    photo = form.get("image")
                    if photo is not None:
                        if not isinstance(photo, UploadFile):
                            raise HTTPException(422, "invalid_image")
                        payload = await photo.read(5 * 1024**2 + 1)
                        await asyncio.to_thread(validate_photo, payload)
                        del payload
            except (ValidationError, ValueError, TypeError):
                raise HTTPException(422, "invalid_input") from None
            weather = Weather(status="disabled")
            if settings.weather_enabled:
                from services.api.weather import forecast

                weather = await forecast(data.district_id)
            try:
                knowledge, cards, sources, ai = await advise(data, settings, weather)
            except (OSError, ValueError, KeyError):
                raise HTTPException(503, "unavailable") from None
            return Result(
                crop=data.crop,
                growth_stage=data.growth_stage,
                request_id=str(uuid.uuid4()),
                message_bn="পূর্বাভাস ও জমির তথ্য থেকে শর্তসাপেক্ষ সতর্কতা; রোগ নির্ণয় নয়।",
                observations=data.symptoms,
                district_id=data.district_id,
                image=ImageStatus(
                    status="validated_not_analyzed" if photo else "not_provided",
                    message_bn="ছবিটি গ্রহণ ও যাচাই করা হয়েছে। কোনো মডেল দিয়ে ছবি বিশ্লেষণ বা রোগ শনাক্ত করা হয়নি।"
                    if photo
                    else "ছবি দেওয়া হয়নি; আপনার দেওয়া ফসল ও জমির তথ্য থেকে নির্দেশনা সাজানো হয়েছে।",
                ),
                ai=ai,
                advice=cards,
                sources=sources,
                weather=weather,
                next_steps_bn=[
                    "লক্ষণ বাড়লে বা একাধিক গাছে ছড়ালে স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তাকে জানান।",
                    "দিনের আলোতে পাতার দুই পাশ ও পুরো গাছের ছবি রাখুন, যাতে বিশেষজ্ঞকে দেখাতে পারেন।",
                ] if data.symptoms else [
                    "পূর্বাভাস ও আপনার মাঠের অবস্থা না মিললে স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার পরামর্শ নিন।",
                ],
                limitations_bn=[
                    "পূর্বাভাস জেলার নির্দিষ্ট স্থানের; আপনার জমিতে মাপা আবহাওয়া নয়।",
                    "পূর্বাভাস অনিশ্চিত; সব সময়ের তথ্য নাও পাওয়া যেতে পারে।",
                    "করণীয় আপনার দেওয়া ফসল ও বৃদ্ধির ধাপের ভিত্তিতে; জমির অবস্থা মিলিয়ে দেখুন।",
                    "প্রাথমিক নির্দেশনা; কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।",
                ] + (["লক্ষণ থেকে রোগ, পোকা বা পুষ্টির ঘাটতি নিশ্চিত করা হয় না।"] if data.symptoms else []),
                knowledge_version=knowledge["version"],
            )

    dist = ROOT / "apps" / "web" / "dist"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    if (dist / "licenses").is_dir():
        app.mount("/licenses", StaticFiles(directory=dist / "licenses"), name="licenses")

    @app.get("/", include_in_schema=False)
    async def index():
        if (dist / "index.html").is_file():
            return FileResponse(dist / "index.html")
        return JSONResponse({"message": "Build apps/web first, or use Vite on port 5173."})

    return app


app = create_app()
