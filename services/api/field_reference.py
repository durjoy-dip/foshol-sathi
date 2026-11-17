"""Reviewed, deterministic educational content. No weather fetch or diagnosis."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from services.api.registry import CROPS, DISTRICTS, CropId

CONTENT = Path(__file__).resolve().parents[2] / "content"


def load(name):
    return json.loads((CONTENT / name).read_text())


def health_options(crop, stage):
    if stage not in CROPS[crop]["stages"]:
        raise ValueError("unsupported stage")
    return [
        r
        for r in load("health_guidance.json")["records"]
        if r["crop"] == crop and ("*" in r["stages"] or stage in r["stages"])
    ]


class HealthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    crop: CropId
    growth_stage: str = Field(default="unknown", max_length=30)
    symptoms: list[str] = Field(min_length=1, max_length=7)

    @model_validator(mode="after")
    def compatible(self):
        allowed = {r["id"] for r in health_options(self.crop, self.growth_stage)}
        if (
            len(set(self.symptoms)) != len(self.symptoms)
            or not set(self.symptoms) <= allowed
            or ("unsure" in self.symptoms and len(self.symptoms) > 1)
        ):
            raise ValueError("unsupported observation combination")
        return self


def health_response(data):
    kb = load("health_guidance.json")
    records = [r for r in health_options(data.crop, data.growth_stage) if r["id"] in data.symptoms]
    ids = {s for r in records for s in r["source_ids"]}
    return {
        "crop": data.crop,
        "growth_stage": data.growth_stage,
        "observations": data.symptoms,
        "guidance": records,
        "sources": [s for s in kb["sources"] if s["id"] in ids],
        "stage_note_bn": "আমনের শীষ বের হওয়া ও ফুলের সময়ে পানির ঘাটতির প্রতি বিশেষ খেয়াল রাখুন; নির্দিষ্ট সেচের পরিমাণ এখানে দেওয়া হয় না।"
        if data.crop == "aman" and data.growth_stage == "flowering"
        else "নির্বাচিত ধাপের জন্য প্রযোজ্য পর্যবেক্ষণ দেখানো হয়েছে।",
        "mode": "source_lookup",
        "diagnosis": None,
    }


def regional_calendar(crop, district):
    if district not in DISTRICTS:
        raise ValueError("unsupported district")
    record = next(
        (
            r
            for r in load("regional_calendars.json")
            if r["crop"] == crop and district in r["district_ids"]
        ),
        None,
    )
    return {
        "crop": crop,
        "district_id": district,
        "status": "available" if record else "unsupported",
        "calendar": record,
    }
