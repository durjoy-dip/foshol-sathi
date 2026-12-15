"""Typed tool catalogue. All agricultural decisions stay in the API services."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from services.api.advisory import load_knowledge
from services.api.climate import climate_advisory, district_weather
from services.api.field_reference import HealthRequest, health_response, load, regional_calendar
from services.api.inputs_guide import GUIDE, GuideRequest, inputs_guide
from services.api.registry import CROPS, DISTRICTS, CropId
from services.api.schemas import Input


class Crop(BaseModel):
    model_config = ConfigDict(extra="forbid")
    crop: CropId


class District(BaseModel):
    model_config = ConfigDict(extra="forbid")
    district_id: str

    @field_validator("district_id")
    @classmethod
    def known_district(cls, value):
        if value not in DISTRICTS:
            raise ValueError("Unsupported district")
        return value


class Forecast(District):
    calendar_day: Literal["tomorrow"] | None = None


class Calendar(Crop, District):
    pass


class Climate(Input):
    # No implicit tomato selection by a client.
    crop: CropId
    growth_stage: str


@dataclass(frozen=True)
class Tool:
    model: type[BaseModel]
    description: str

    def describe(self, name):
        return {
            "name": name,
            "description": self.description,
            "inputSchema": self.model.model_json_schema(),
            "annotations": {"readOnlyHint": True},
        }


TOOLS = {
    "get_district_weather": Tool(
        Forecast,
        "Read the district outlook or tomorrow in Bangladesh. Check status and partial periods.",
    ),
    "get_climate_crop_advisory": Tool(
        Climate,
        "Rank sourced precautions for the crop, stage, district and observed symptoms. Pass [] for no observations.",
    ),
    "triage_crop_health": Tool(
        HealthRequest,
        "Check urgency and referral steps from observed symptoms and optional field context. No diagnosis.",
    ),
    "get_regional_crop_calendar": Tool(
        Calendar, "Look up the regional calendar. Unmapped districts return unsupported."
    ),
    "get_fertilizer_ipm_guide": Tool(
        GuideRequest,
        "Read seasonal nutrient references or safe IPM steps. A district enables rain checks.",
    ),
    "list_disease_references": Tool(
        Crop, "Browse educational examples, photo credits, licences and sources for one crop."
    ),
}
RESOURCES = {
    "foshol://knowledge/sources": "Knowledge versions and cited sources",
    "foshol://registry/crops-and-districts": "Crop, stage, observation and district identifiers",
}


def resource(uri):
    health = load("health_guidance.json")
    if uri == "foshol://knowledge/sources":
        kb = load_knowledge()
        return {
            "version": kb["version"],
            "review_status": kb["review_status"],
            "sources": kb["sources"],
            "health": {"version": health["version"], "sources": health["sources"]},
            "inputs": {"version": GUIDE["version"], "sources": list(GUIDE["sources"].values())},
        }
    if uri == "foshol://registry/crops-and-districts":
        return {
            "crops": list(CROPS.values()),
            "districts": [{"id": key, "label_bn": value[0]} for key, value in DISTRICTS.items()],
            "health_observations": [
                {
                    k: row[k]
                    for k in ("id", "crop", "stages", "label_bn", "triage_questions")
                    if k in row
                }
                for row in health["records"]
            ],
            "triage_questions": health["triage_questions"],
            "input_stages": {key: list(c["stages"]) for key, c in GUIDE["crops"].items()},
            "issues": GUIDE["issues"],
        }
    raise KeyError(uri)


async def execute(data, settings):
    if isinstance(data, Forecast):
        result = await district_weather(data.district_id, settings, data.calendar_day)
    elif isinstance(data, Climate):
        result = await climate_advisory(data, settings)
    elif isinstance(data, HealthRequest):
        return health_response(data)
    elif isinstance(data, Calendar):
        return regional_calendar(data.crop, data.district_id)
    elif isinstance(data, GuideRequest):
        result = await inputs_guide(data, settings)
    elif isinstance(data, Crop):
        records = [r for r in load("disease_library.json") if r["crop"] == data.crop]
        ids = {key for r in records for key in r["source_ids"]}
        return {
            "crop": data.crop,
            "references": records,
            "sources": [s for s in load("health_guidance.json")["sources"] if s["id"] in ids],
        }
    else:
        raise TypeError("Unsupported tool")
    return result.model_dump(mode="json")
