"""MCP transport, grounding, safe defaults and judge-facing status."""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from services.api import weather
from services.api.admission import BODY_LIMIT, CLIENT_LIMIT
from services.api.advisory import load_knowledge
from services.api.field_reference import HealthRequest, health_response, load
from services.api.local_model import LOCK
from services.api.main import Settings, create_app
from services.api.schemas import Weather
from services.mcp.server import PROTOCOLS, PUBLIC_ORIGIN

AMAN = {
    "crop": "aman",
    "growth_stage": "vegetative",
    "symptoms": ["spots"],
    "context_answers": {"spread": "widespread", "soil": "wet", "irrigation": "recent"},
}
EXAMPLES = {
    "get_district_weather": {"district_id": "dhaka", "calendar_day": "tomorrow"},
    "get_climate_crop_advisory": {
        "crop": "tomato",
        "district_id": "dhaka",
        "growth_stage": "vegetative",
        "symptoms": ["spots", "waterlogged"],
    },
    "triage_crop_health": AMAN,
    "get_regional_crop_calendar": {"crop": "potato", "district_id": "dhaka"},
    "get_fertilizer_ipm_guide": {
        "crop": "aman",
        "mode": "ipm",
        "growth_stage": "vegetative",
        "issue_id": "waterlogged",
    },
    "list_disease_references": {"crop": "tomato"},
}
RESOURCE_URIS = ["foshol://knowledge/sources", "foshol://registry/crops-and-districts"]


def rpc(method, params=None, ident=1):
    return {
        "jsonrpc": "2.0",
        "id": ident,
        "method": method,
        "params": params if params is not None else {},
    }


def call(name, args):
    return rpc("tools/call", {"name": name, "arguments": args})


@pytest.fixture
def client():
    with TestClient(create_app(Settings())) as c:
        yield c


def result(client, message):
    response = client.post(
        "/mcp", json=message, headers={"Accept": "application/json, text/event-stream"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["jsonrpc"] == "2.0" and body["id"] == message["id"]
    return body["result"]


def content(response):
    assert response["isError"] is False
    data = response["structuredContent"]
    assert json.loads(response["content"][0]["text"]) == data
    assert data["diagnosis"] is None and data["prescription_issued"] is False
    return data


@pytest.mark.parametrize("version", [*PROTOCOLS, "unknown"])
def test_handshake_and_discovery(client, version):
    init = result(
        client,
        rpc(
            "initialize",
            {
                "protocolVersion": version,
                "clientInfo": {"name": "judge", "version": "1"},
                "capabilities": {},
            },
            ident="hello",
        ),
    )
    assert init["protocolVersion"] == (version if version in PROTOCOLS else PROTOCOLS[0])
    assert set(init["capabilities"]) == {"tools", "resources"}
    assert init["serverInfo"]["version"] == client.app.version
    response = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert response.status_code == 202 and response.content == b""
    assert result(client, rpc("ping", ident=0)) == {}
    tools = result(client, rpc("tools/list"))["tools"]
    assert len(tools) == 6 and {tool["name"] for tool in tools} == set(EXAMPLES)
    for tool in tools:
        assert tool["annotations"]["readOnlyHint"]
        schema = tool["inputSchema"]
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert set(schema["required"]) <= EXAMPLES[tool["name"]].keys()


@pytest.mark.parametrize("name", EXAMPLES)
def test_grounded_tools(client, name):
    args = EXAMPLES[name]
    data = content(result(client, call(name, args)))
    if name == "get_district_weather":
        assert data["status"] == "disabled" and not data["periods"]
    elif name == "get_climate_crop_advisory":
        assert data["advice"][0]["id"] == "drainage"
        assert data["image"]["analyzed_by_model"] is False
        assert data["ai"]["mode"] == "source_lookup"
        assert data["sources"] and data["knowledge_version"] == load_knowledge()["version"]
    elif name == "triage_crop_health":
        assert data["triage_level"] == "escalate"
        assert data == dict(health_response(HealthRequest(**args)), prescription_issued=False)
    elif name == "get_regional_crop_calendar":
        assert data["calendar"]["region_bn"] == "ঢাকা" and data["calendar"]["source_url"]
        unmapped = content(result(client, call(name, dict(args, district_id="feni"))))
        assert unmapped["status"] == "unsupported" and unmapped["calendar"] is None
    elif name == "get_fertilizer_ipm_guide":
        assert len(data["ipm_steps"]) == 4
        assert "সব পানি বের করবেন না" in data["ipm_steps"][0]["text_bn"]
        assert data["fertilizer"] is None and data["sources"]
    else:
        assert len(data["references"]) == 3
        assert all(
            r["crop"] == "tomato" and r["image"] == r["images"][0] for r in data["references"]
        )
        assert data["sources"]


def test_weather_and_guide_reuse_forecast(monkeypatch):
    fetch = AsyncMock(return_value=Weather(status="available", precipitation_mm=8))
    monkeypatch.setattr(weather, "forecast", fetch)
    with TestClient(create_app(Settings(weather_enabled=True))) as c:
        name = "get_district_weather"
        assert content(result(c, call(name, EXAMPLES[name])))["precipitation_mm"] == 8
        fetch.assert_awaited_once_with("dhaka", calendar_day="tomorrow")
        data = content(
            result(
                c,
                call(
                    "get_fertilizer_ipm_guide",
                    {
                        "crop": "potato",
                        "mode": "fertilizer",
                        "growth_stage": "harvest",
                        "district_id": "dhaka",
                    },
                ),
            )
        )
        assert data["weather_warning_bn"] and data["fertilizer"]["reference"] is None
        fetch.assert_awaited_with("dhaka")


def test_resources(client):
    resources = result(client, rpc("resources/list"))["resources"]
    assert [r["uri"] for r in resources] == RESOURCE_URIS

    def read(uri):
        (item,) = result(client, rpc("resources/read", {"uri": uri}))["contents"]
        assert item["uri"] == uri and item["mimeType"] == "application/json"
        return json.loads(item["text"])

    knowledge = read(RESOURCE_URIS[0])
    assert knowledge["sources"] == load_knowledge()["sources"]
    registry = read(RESOURCE_URIS[1])
    assert len(registry["districts"]) == 64 and len(registry["crops"]) == 3
    assert set(registry["triage_questions"]) >= AMAN["context_answers"].keys()


@pytest.mark.parametrize(
    "name,patch",
    [
        ("get_district_weather", {"district_id": "unknown"}),
        ("get_district_weather", {"calendar_day": "yesterday"}),
        ("get_climate_crop_advisory", {"crop": "aman"}),
        ("get_climate_crop_advisory", {"growth_stage": "tuber"}),
        ("get_climate_crop_advisory", {"symptoms": ["unsure", "waterlogged"]}),
        ("triage_crop_health", {"context_answers": {"spread": "guess"}}),
        ("triage_crop_health", {"image": "photo.jpg"}),
        ("get_regional_crop_calendar", {"district_id": "invalid"}),
        ("get_fertilizer_ipm_guide", {"issue_id": "dose"}),
        ("get_fertilizer_ipm_guide", {"dose": "10"}),
        ("list_disease_references", {"crop": "boro"}),
    ],
)
def test_tool_input_errors_precede_service_calls(monkeypatch, name, patch):
    execute = AsyncMock(side_effect=AssertionError)
    monkeypatch.setattr("services.mcp.server.execute", execute)
    with TestClient(create_app(Settings(weather_enabled=True, local_ai=True))) as c:
        body = result(c, call(name, {**EXAMPLES[name], **patch}))
        assert body["isError"] and "structuredContent" not in body
    execute.assert_not_awaited()


@pytest.mark.parametrize(
    "msg,code",
    [
        (b"{", -32700),
        (b"\xff", -32700),
        (b'{"id":1,"id":2}', -32700),
        ([], -32600),
        ({"id": 1, "method": "ping"}, -32600),
        (rpc("ping", ident=True), -32600),
        (rpc("tools/list", []), -32602),
        (rpc("tools/call", {"name": []}), -32602),
        (call("write", {}), -32602),
        (rpc("resources/read", {"uri": "file:///etc/passwd"}), -32002),
        (rpc("write"), -32601),
    ],
)
def test_protocol_errors(client, msg, code):
    raw = msg if isinstance(msg, bytes) else json.dumps(msg).encode()
    reply = client.post("/mcp", content=raw, headers={"Content-Type": "application/json"}).json()
    assert reply["error"]["code"] == code and "result" not in reply


def test_mcp_preflight_for_configured_browser_clients(client):
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type, mcp-protocol-version",
    }
    response = client.options("/mcp", headers=headers)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == headers["Origin"]
    assert "MCP-Protocol-Version" in response.headers["access-control-allow-headers"]
    headers["Origin"] = "https://invalid.example"
    assert client.options("/mcp", headers=headers).status_code == 400


def test_provider_failure_does_not_leak_details(client, monkeypatch):
    monkeypatch.setattr(
        "services.mcp.server.execute", AsyncMock(side_effect=TimeoutError("private"))
    )
    response = client.post("/mcp", json=call("triage_crop_health", AMAN))
    assert response.json() == {
        "jsonrpc": "2.0",
        "id": 1,
        "error": {"code": -32603, "message": "Service unavailable"},
    }


def test_transport_policy_and_shared_limits(client):
    assert client.get("/mcp").status_code == 405
    assert client.get("/mcp", headers={"Origin": "null"}).status_code == 403
    for origin in ["https://invalid.example", PUBLIC_ORIGIN + ".example"]:
        assert client.post("/mcp", json=rpc("ping"), headers={"Origin": origin}).status_code == 403
    assert (
        client.post("/mcp", json=rpc("ping"), headers={"Origin": PUBLIC_ORIGIN}).status_code == 200
    )
    assert client.post("/mcp", files={"image": b"x"}).status_code == 415
    assert (
        client.post("/mcp", json=rpc("ping"), headers={"MCP-Protocol-Version": "bad"}).status_code
        == 400
    )
    assert client.post("/mcp", content=b"X" * (BODY_LIMIT + 1)).status_code == 413
    for _ in range(CLIENT_LIMIT - 6):
        result(client, rpc("ping"))
    assert client.post("/api/v1/crop-health", json=AMAN).status_code == 429


def test_stdio_round_trip_and_bounded_recovery():
    messages = [
        rpc("initialize"),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        rpc("tools/list"),
        rpc("resources/list"),
        rpc("resources/read", {"uri": RESOURCE_URIS[1]}),
        *(call(name, args) for name, args in EXAMPLES.items()),
    ]
    stream = (
        b"x" * (BODY_LIMIT + 1)
        + b"\n"
        + b"\n".join(json.dumps(m).encode() for m in messages)
        + b"\n"
    )
    run = subprocess.run(
        [sys.executable, "-m", "services.mcp.server"],
        input=stream,
        capture_output=True,
        check=True,
        timeout=15,
        env=dict(os.environ, ADVISORY_AI_MODE="lookup", WEATHER_ENABLED="false"),
    )
    replies = [json.loads(line) for line in run.stdout.splitlines()]
    assert len(replies) == len(messages) and replies[0]["error"]["code"] == -32600
    assert replies[1]["result"]["protocolVersion"] == PROTOCOLS[0]
    assert len(replies[2]["result"]["tools"]) == 6
    assert len(replies[3]["result"]["resources"]) == 2
    assert replies[4]["result"]["contents"][0]["uri"] == RESOURCE_URIS[1]
    for reply in replies[5:]:
        content(reply["result"])


def test_system_summary_and_document_routes(client):
    info = client.get("/api/v1/system-summary").json()
    assert info["app_version"] == client.app.version and not info["weather_enabled"]
    assert info["ai_configured"] == client.get("/api/v1/options").json()["ai_configured"]
    assert (info["model_repo"], info["model_revision"]) == (LOCK["repo"], LOCK["revision"])
    assert info["district_count"] == 64 and info["crop_count"] == 3
    assert info["knowledge_version"] == load_knowledge()["version"]
    assert info["regional_calendar_count"] == len(load("regional_calendars.json"))
    assert info["disease_image_count"] == sum(
        len(r["images"]) for r in load("disease_library.json")
    )
    assert info["photo_upload_policy"] == "disabled" and "pending" in info["review_status"]
    assert info["mcp_tool_count"] == 6 and set(info["mcp_tools"]) == set(EXAMPLES)
    assert set(info["mcp_resources"]) == set(RESOURCE_URIS)
    assert "swagger-ui" in client.get("/api/docs").text
    assert "redoc" in client.get("/api/redoc").text
    assert "/mcp" in client.get("/openapi.json").json()["paths"]
    page = client.get("/docs")
    assert page.content == client.get("/").content
    if Path("apps/web/dist/index.html").exists():
        assert page.status_code == 200 and 'id="root"' in page.text
    else:
        assert page.status_code == 503
