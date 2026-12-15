"""Public release metadata, restricted to non-sensitive registry facts."""

from typing import Literal

from pydantic import BaseModel

from services.api import VERSION
from services.api.field_reference import load
from services.api.local_model import LOCK
from services.api.registry import CROPS, DISTRICTS
from services.mcp.server import PROTOCOLS
from services.mcp.tools import RESOURCES, TOOLS


class SystemSummary(BaseModel):
    app_version: str
    ai_configured: bool
    model_repo: str
    model_revision: str
    weather_enabled: bool
    district_count: int
    crop_count: int
    knowledge_version: str
    disease_reference_count: int
    disease_image_count: int
    regional_calendar_count: int
    mcp_protocol_version: str
    mcp_tool_count: int
    mcp_tools: dict[str, str]
    mcp_resources: dict[str, str]
    photo_upload_policy: Literal["disabled"]
    review_status: str


def system_summary(kb, ai_configured, weather_enabled):
    records = load("disease_library.json")
    return SystemSummary(
        app_version=VERSION,
        ai_configured=ai_configured,
        model_repo=LOCK["repo"],
        model_revision=LOCK["revision"],
        weather_enabled=weather_enabled,
        district_count=len(DISTRICTS),
        crop_count=len(CROPS),
        knowledge_version=kb["version"],
        disease_reference_count=len(records),
        disease_image_count=sum(len(row["images"]) for row in records),
        regional_calendar_count=len(load("regional_calendars.json")),
        mcp_protocol_version=PROTOCOLS[0],
        mcp_tool_count=len(TOOLS),
        mcp_tools={name: tool.description for name, tool in TOOLS.items()},
        mcp_resources=RESOURCES,
        photo_upload_policy="disabled",
        review_status=kb["review_status"],
    )
