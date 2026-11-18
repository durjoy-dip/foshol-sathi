"""One canonical crop/stage and location registry; exposed through options."""

import json
import math
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

CropId = Literal["tomato", "aman", "potato"]
CROPS = {
    "tomato": {
        "id": "tomato",
        "label_bn": "টমেটো",
        "stages": {
            "unknown": "জানি না",
            "seedling": "চারা / রোপণ",
            "vegetative": "গাছের বৃদ্ধি",
            "flowering": "ফুল / ফল ধরা",
            "harvest": "ফল সংগ্রহ",
        },
        "calendar_url": "https://www.bamis.gov.bd/calendar/1/13/9/",
        "calendar_scope": "ঢাকা অঞ্চলের রবি টমেটোর পঞ্জিকা; সেপ্টেম্বর–ফেব্রুয়ারি জুড়ে ফসলের ধাপ। এটি সবার বপনের সময় নয়।",
    },
    "aman": {
        "id": "aman",
        "label_bn": "আমন ধান",
        "stages": {
            "unknown": "জানি না",
            "seedling": "বীজতলা / চারা রোপণ",
            "vegetative": "কুশি গজানো",
            "flowering": "শীষ বের হওয়া / ফুল",
            "grain": "দানা গঠন",
            "harvest": "পরিপক্বতা / কর্তন",
        },
        "calendar_url": "https://www.bamis.gov.bd/calendar/1/74/9/",
        "calendar_scope": "ঢাকা অঞ্চলের আমন পঞ্জিকা; জুন–নভেম্বর জুড়ে ফসলের ধাপ। আউশ/বোরো বা সব জাতের জন্য নয়।",
    },
    "potato": {
        "id": "potato",
        "label_bn": "আলু",
        "stages": {
            "unknown": "জানি না",
            "seedling": "অঙ্কুরোদগম / চারা",
            "vegetative": "অঙ্গজ বৃদ্ধি",
            "tuber": "কন্দ গঠন / বড় হওয়া",
            "harvest": "পরিপক্বতা / সংগ্রহ",
        },
        "calendar_url": "https://www.bamis.gov.bd/calendar/1/52/9/",
        "calendar_scope": "ঢাকা অঞ্চলের আলুর পঞ্জিকা; অক্টোবর–জানুয়ারি জুড়ে ফসলের ধাপ। নির্দিষ্ট জমির রোপণ বা সংগ্রহের তারিখ নয়।",
    },
}


class CropRegistryEntry(BaseModel):
    id: CropId
    label_bn: str
    stages: dict[str, str]
    calendar_url: str
    calendar_scope: str
    symptom_ids: list[str]


for ident, crop in CROPS.items():
    crop["symptom_ids"] = (
        ["spots", "yellowing", "curling", "wilting", "waterlogged", "unsure"]
        if ident == "tomato"
        else ["waterlogged", "unsure"]
    )
    CropRegistryEntry.model_validate(crop)

LOCATIONS = json.loads((Path(__file__).resolve().parents[2] / "content/locations.json").read_text())
DISTRICTS = {
    r["id"]: (r["label_bn"], r["latitude"], r["longitude"]) for r in LOCATIONS["locations"]
}
assert len(DISTRICTS) == 64 and all(
    math.isfinite(a) and math.isfinite(b) and 20 <= a <= 27 and 88 <= b <= 93
    for _, a, b in DISTRICTS.values()
)


class CropContext(BaseModel):
    crop: CropId = "tomato"
    growth_stage: str = "unknown"
    district_id: str

    @field_validator("district_id")
    @classmethod
    def district(cls, v):
        if v not in DISTRICTS:
            raise ValueError("unsupported district")
        return v

    @model_validator(mode="after")
    def stage(self):
        if self.growth_stage not in CROPS[self.crop]["stages"]:
            raise ValueError("stage incompatible with crop")
        return self


class ConversationContext(BaseModel):
    crop: CropId
    district_id: str = Field(max_length=80)
    growth_stage: str = "unknown"
    topic: str = Field(default="", max_length=30)
    requires_crop_confirmation: bool = False
    forecast_period: Literal["rolling", "tomorrow"] | None = None
    soil_moisture: Literal["unknown", "dry", "wet"] = "unknown"
    forecast_day: date | None = None
