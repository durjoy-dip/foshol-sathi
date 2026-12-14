"""Reviewed, deterministic educational content. No weather fetch or diagnosis."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from services.api.registry import CROPS, DISTRICTS, CropId

CONTENT = Path(__file__).resolve().parents[2] / "content"


def load(name):
    return json.loads((CONTENT / name).read_text())


def _options(kb, crop, stage):
    if stage not in CROPS[crop]["stages"]:
        raise ValueError("unsupported stage")
    for record in kb["records"]:
        if record["crop"] != crop or not ("*" in record["stages"] or stage in record["stages"]):
            continue
        yield record


def health_options(crop, stage):
    kb = load("health_guidance.json")
    options = []
    for record in _options(kb, crop, stage):
        option = record.copy()
        option.pop("triage_rules", None)
        option["triage_questions"] = [
            {"id": key, **kb["triage_questions"][key]} for key in record.get("triage_questions", [])
        ]
        options.append(option)
    return options


class HealthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    crop: CropId
    growth_stage: str = Field(default="unknown", max_length=30)
    symptoms: list[str] = Field(min_length=1, max_length=7)
    context_answers: dict[str, str] = Field(default_factory=dict, max_length=4, strict=True)

    @model_validator(mode="after")
    def compatible(self):
        options = health_options(self.crop, self.growth_stage)
        allowed = {r["id"] for r in options}
        if (
            len(set(self.symptoms)) != len(self.symptoms)
            or not set(self.symptoms) <= allowed
            or ("unsure" in self.symptoms and len(self.symptoms) > 1)
        ):
            raise ValueError("unsupported observation combination")
        questions = {
            q["id"]: q["choices"]
            for record in options
            if record["id"] in self.symptoms
            for q in record["triage_questions"]
        }
        if any(value not in questions.get(key, {}) for key, value in self.context_answers.items()):
            raise ValueError("unsupported observation context")
        return self


class Observation(BaseModel):
    id: str
    crop: CropId
    label_bn: str
    stages: list[str]
    observe_bn: str
    action_bn: str
    escalation_bn: str
    source_ids: list[str]
    review_status: str


class TriageQuestion(BaseModel):
    id: str
    label_bn: str
    choices: dict[str, str]


class HealthOption(Observation):
    triage_questions: list[TriageQuestion]


class HealthResult(BaseModel):
    crop: CropId
    growth_stage: str
    observations: list[str]
    guidance: list[Observation]
    sources: list[dict[str, str]]
    stage_note_bn: str
    mode: Literal["source_lookup"]
    diagnosis: None
    triage_level: Literal["watch", "caution", "escalate"]
    triage_label_bn: str
    context_summary_bn: str
    context_notes_bn: list[str]
    action_bn: str
    escalation_bn: str


def _triage(kb, records, answers):
    # Levels guide field checks and referrals. They are not disease probabilities.
    levels = ("watch", "caution", "escalate")
    keys = dict.fromkeys(key for record in records for key in record.get("triage_rules", []))
    matches = []
    for key in keys:
        rule = kb["triage_rules"][key]
        if all(answers.get(k) == v for k, v in rule["when"].items()):
            matches.append(rule)
    level = max((rule["level"] for rule in matches), key=levels.index, default="watch")
    summary = " · ".join(
        question["choices"][answers[key]]
        for key, question in kb["triage_questions"].items()
        if key in answers
    )
    notes = [r["action_bn"] for r in matches if "action_bn" in r]
    escalation = [r["escalation_bn"] for r in matches if "escalation_bn" in r]
    # The crop-specific water rule always takes precedence, including Aman.
    first = records[0]
    action = first["action_bn"]
    if notes and first["id"] != "waterlogged":
        action = notes.pop(0)
    return {
        "triage_level": level,
        "triage_label_bn": kb["triage_labels"][level],
        "context_summary_bn": summary,
        "context_notes_bn": notes,
        "action_bn": action,
        "escalation_bn": " ".join(escalation) or first["escalation_bn"],
    }


def health_response(data):
    kb = load("health_guidance.json")
    records = [r for r in _options(kb, data.crop, data.growth_stage) if r["id"] in data.symptoms]
    records.sort(key=lambda r: r["id"] != "waterlogged")
    ids = {s for r in records for s in r["source_ids"]}
    return {
        **_triage(kb, records, data.context_answers),
        "crop": data.crop,
        "growth_stage": data.growth_stage,
        "observations": data.symptoms,
        "guidance": [{key: r[key] for key in Observation.model_fields} for r in records],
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
