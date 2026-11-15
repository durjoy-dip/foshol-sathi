from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SYMPTOMS = {
    "spots": "পাতায় দাগ",
    "yellowing": "পাতা হলুদ হচ্ছে",
    "curling": "পাতা কুঁকড়ে যাচ্ছে",
    "wilting": "গাছ নুইয়ে পড়ছে",
    "waterlogged": "জমিতে পানি জমেছে",
    "unsure": "ঠিক বুঝতে পারছি না",
}
from services.api.registry import CROPS, DISTRICTS, CropContext


class Input(CropContext):
    model_config = ConfigDict(extra="forbid")
    symptoms: list[str] = Field(min_length=0, max_length=6)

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

    @model_validator(mode="after")
    def crop_observations(self):
        if any(s not in CROPS[self.crop]["symptom_ids"] for s in self.symptoms):
            raise ValueError("Observation unsupported for this crop")
        return self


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
    group: str = "watch"
    crop: str = "tomato"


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


class ForecastPeriod(BaseModel):
    start: str
    end: str
    complete: bool
    precipitation_mm: float | None = None
    temperature_min_c: float | None = None
    temperature_max_c: float | None = None
    humidity_min_pct: float | None = None
    humidity_max_pct: float | None = None


class Weather(BaseModel):
    periods: list[ForecastPeriod] = Field(default_factory=list)
    calendar_day: str | None = None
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

    def rain_in_outlook(self):
        """Presence in an available interval, never flooding/leaf-wetness inference."""
        return self.status == "available" and (
            (self.precipitation_mm or 0) > 0
            or any((p.precipitation_mm or 0) > 0 for p in self.periods)
        )


class Result(BaseModel):
    crop: str = "tomato"
    growth_stage: str = "unknown"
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
