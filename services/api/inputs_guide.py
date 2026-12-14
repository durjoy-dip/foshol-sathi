"""Read-only BARC reference tables and field checks. No product dose calculation."""

import asyncio
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from services.api import weather
from services.api.field_reference import load
from services.api.registry import DISTRICTS, CropId
from services.api.schemas import Weather

GUIDE = load("fertilizer_ipm.json")
Mode = Literal["fertilizer", "ipm"]


class GuideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    crop: CropId
    mode: Mode
    growth_stage: str = Field(max_length=30)
    issue_id: str | None = Field(default=None, max_length=30)
    district_id: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def compatible(self):
        crop = GUIDE["crops"][self.crop]
        if self.growth_stage not in crop["stages"]:
            raise ValueError("Unsupported stage")
        if self.district_id is not None and self.district_id not in DISTRICTS:
            raise ValueError("Unsupported district")
        if self.mode == "ipm":
            if self.issue_id not in crop["actions_bn"]:
                raise ValueError("Choose a supported issue")
        elif self.issue_id is not None:
            raise ValueError("Issues only apply to IPM")
        return self


class GuideOptions(BaseModel):
    crop: CropId
    stages: dict[str, str]
    issues: dict[str, str]


class Nutrient(BaseModel):
    symbol: str
    name_bn: str
    ranges: list[str | None] = Field(min_length=4, max_length=4)


class Reference(BaseModel):
    scope_bn: str
    unit: Literal["kg nutrient/ha"]
    classes_bn: list[str] = Field(min_length=4, max_length=4)
    nutrients: list[Nutrient]


class Fertilizer(BaseModel):
    products_bn: list[str]
    timing_bn: str
    placement_bn: str
    disclaimer_bn: str
    reference: Reference | None


class Step(BaseModel):
    title_bn: str
    text_bn: str


class GuideSource(BaseModel):
    id: str
    title: str
    url: str
    scope_bn: str


class GuideResult(BaseModel):
    version: str
    crop: CropId
    mode: Mode
    growth_stage: str
    stage_bn: str
    issue_bn: str | None
    district_id: str | None
    weather: Weather
    weather_warning_bn: str | None
    fertilizer: Fertilizer | None
    ipm_steps: list[Step]
    safety_bn: str
    sources: list[GuideSource]
    review_status: str
    prescription_issued: Literal[False] = False
    diagnosis: None = None


def guide_options(crop: CropId) -> GuideOptions:
    record = GUIDE["crops"][crop]
    return GuideOptions(
        crop=crop,
        stages={key: value["label_bn"] for key, value in record["stages"].items()},
        issues={key: GUIDE["issues"][key] for key in record["actions_bn"]},
    )


async def inputs_guide(data: GuideRequest, settings) -> GuideResult:
    record = GUIDE["crops"][data.crop]
    stage = record["stages"][data.growth_stage]
    outlook = Weather(status="disabled" if data.district_id else "no_location")
    if data.district_id and settings.weather_enabled:
        try:
            async with asyncio.timeout(10):
                outlook = await weather.forecast(data.district_id)
        except (TimeoutError, OSError):
            outlook = Weather(status="unavailable")

    ids = ["bamis-" + data.crop]
    fertilizer = None
    steps = []
    if data.mode == "fertilizer":
        ids.extend(["barc-" + data.crop, "method"])
        fertilizer = Fertilizer(
            products_bn=stage["products_bn"],
            timing_bn=stage["timing_bn"],
            placement_bn=stage["placement_bn"],
            disclaimer_bn=GUIDE["disclaimer_bn"],
            reference=record["reference"] if stage["products_bn"] else None,
        )
    else:
        ids.extend(["ipm", "dae", "ais", "ais-hotline", "bee", "phi", *record["ipm_source_ids"]])
        steps = [Step(**item) for item in GUIDE["steps"]]
        # Preserve the crop's field action first, especially for standing water.
        steps[0].text_bn = record["actions_bn"][data.issue_id] + " " + steps[0].text_bn
    ids.extend(["fungal", "bacterial"])
    warning = None
    if outlook.rain_in_outlook():
        warning = GUIDE["rain_warning_bn"]
        ids.append("rain")

    return GuideResult(
        version=GUIDE["version"],
        crop=data.crop,
        mode=data.mode,
        growth_stage=data.growth_stage,
        stage_bn=stage["label_bn"],
        issue_bn=GUIDE["issues"].get(data.issue_id),
        district_id=data.district_id,
        weather=outlook,
        weather_warning_bn=warning,
        fertilizer=fertilizer,
        ipm_steps=steps,
        safety_bn=GUIDE["safety_bn"],
        sources=[GUIDE["sources"][key] for key in ids],
        review_status=GUIDE["review_status"],
    )
