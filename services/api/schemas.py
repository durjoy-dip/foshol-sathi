from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SYMPTOMS = {
    "spots": "পাতায় দাগ",
    "yellowing": "পাতা হলুদ হচ্ছে",
    "curling": "পাতা কুঁকড়ে যাচ্ছে",
    "wilting": "গাছ নুইয়ে পড়ছে",
    "waterlogged": "জমিতে পানি জমেছে",
    "unsure": "ঠিক বুঝতে পারছি না",
}
# GeoNames city reference points, verified 2026-11-15; not district centroids.
DISTRICTS = {
    "dhaka": ("ঢাকা", 23.7104, 90.4074),
    "rajshahi": ("রাজশাহী", 24.3740, 88.6011),
}


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    crop: Literal["tomato"]
    symptoms: list[str] = Field(min_length=0, max_length=6)
    district_id: str

    @field_validator("symptoms")
    @classmethod
    def check_symptoms(cls, value):
        if len(set(value)) != len(value) or any(s not in SYMPTOMS for s in value):
            raise ValueError("Unknown or duplicate observation")
        if "unsure" in value and len(value) > 1:
            raise ValueError("Choose unsure alone")
        return value

    @field_validator("district_id")
    @classmethod
    def check_district(cls, value):
        if value is not None and value not in DISTRICTS:
            raise ValueError("Unsupported district")
        return value


class Source(BaseModel):
    id: str
    title: str
    url: str
    checked_on: str
    locator: str
    usage: str


class Advice(BaseModel):
    applicability_bn: str = "সাধারণ শর্তসাপেক্ষ সতর্কতা; রোগ নির্ণয় নয়।"
    id: str
    title_bn: str
    text_bn: str
    source_ids: list[str]


class ImageStatus(BaseModel):
    status: Literal["not_provided", "validated_not_analyzed"]
    analyzed_by_model: Literal[False] = False
    message_bn: str


class AIStatus(BaseModel):
    mode: Literal["source_lookup", "ai_selection"]
    model: str | None = None
    method: Literal["none", "local_reranking", "ollama_selection"] = "none"
    reason: Literal["not_configured", "provider_failed", "completed"]
    message_bn: str


class Weather(BaseModel):
    provider: str = "MET Norway"
    updated_at: str | None = None
    expires_at: str | None = None
    temperature_min_c: float | None = None
    temperature_max_c: float | None = None
    humidity_min_pct: float | None = None
    humidity_max_pct: float | None = None
    status: Literal["disabled", "no_location", "unavailable", "available"]
    retrieved_at: str | None = None
    forecast_start: str | None = None
    forecast_end: str | None = None
    precipitation_mm: float | None = None
    note_bn: str | None = None
    source_url: str | None = None
    advice_source_ids: list[str] = Field(default_factory=list)


class Result(BaseModel):
    review_status_bn: str = "কৃষি বিশেষজ্ঞের পর্যালোচনা ও কৃষকের ব্যবহার পরীক্ষা বাকি।"
    request_id: str
    analysis_mode: Literal["advisory_only"] = "advisory_only"
    status: Literal["unknown"] = "unknown"
    finding: None = None
    message_bn: str
    observations: list[str]
    district_id: str | None
    image: ImageStatus
    ai: AIStatus
    advice: list[Advice]
    sources: list[Source]
    weather: Weather
    next_steps_bn: list[str]
    limitations_bn: list[str]
    knowledge_version: str
