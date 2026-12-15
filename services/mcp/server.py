"""Stateless MCP server over newline-delimited stdio and JSON Streamable HTTP."""

import asyncio
import json
import sys
from urllib.parse import urlsplit

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from services.api import VERSION
from services.api.admission import BODY_LIMIT
from services.mcp.tools import RESOURCES, TOOLS, execute, resource

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26")
PUBLIC_ORIGIN = "https://foshol-sathi.calmmoss-259d9ef3.eastasia.azurecontainerapps.io"


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def error(code, message, request_id=None):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def invalid_number(value):
    raise ValueError("Non-finite number")


async def dispatch(message, settings):
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return error(-32600, "Invalid request")
    method = message.get("method")
    ident = message.get("id")
    if not isinstance(method, str) or not method:
        return error(-32600, "Invalid request")
    if "id" not in message:
        # Notifications (including notifications/initialized) never invoke tools.
        return None
    if type(ident) not in (int, str):
        return error(-32600, "Invalid request")
    params = message.get("params", {})
    invalid = error(-32602, "Invalid parameters", ident)
    if not isinstance(params, dict):
        return invalid
    if method == "initialize":
        requested = params.get("protocolVersion", PROTOCOLS[0])
        if not isinstance(requested, str) or any(
            not isinstance(params.get(k, {}), dict) for k in ("clientInfo", "capabilities")
        ):
            return invalid
        result = {
            "protocolVersion": requested if requested in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
            },
            "serverInfo": {"name": "foshol-sathi", "version": VERSION},
            "instructions": "Read-only field guidance. No diagnosis, upload or chemical prescription. Use the registry for supported IDs.",
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [tool.describe(name) for name, tool in TOOLS.items()]}
    elif method == "resources/list":
        result = {
            "resources": [
                {"uri": uri, "name": name, "mimeType": "application/json"}
                for uri, name in RESOURCES.items()
            ]
        }
    elif method == "resources/templates/list":
        result = {"resourceTemplates": []}
    elif method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str):
            return invalid
        if uri not in RESOURCES:
            return error(-32002, "Resource not found", ident)
        result = {
            "contents": [
                {"uri": uri, "mimeType": "application/json", "text": encode(resource(uri))}
            ]
        }
    elif method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        if not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict):
            return invalid
        try:
            data = TOOLS[name].model.model_validate(args, strict=True)
        except ValidationError:
            # Keep user input out of public error details.
            result = {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": "Invalid tool arguments. Check the input schema and registry.",
                    }
                ],
            }
        else:
            payload = await execute(data, settings)
            payload.update(diagnosis=None, prescription_issued=False)
            result = {
                "content": [{"type": "text", "text": encode(payload)}],
                "structuredContent": payload,
                "isError": False,
            }
    else:
        return error(-32601, "Method not found", ident)
    return {"jsonrpc": "2.0", "id": ident, "result": result}


async def handle(raw: bytes, settings):
    if len(raw) > BODY_LIMIT:
        return error(-32600, "Message too large")
    try:
        message = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=invalid_number
        )
        # Reject invalid Unicode escapes and floating-point overflow before echoing an ID.
        encode(message).encode("utf-8")
    except (ValueError, RecursionError):
        return error(-32700, "Parse error")
    try:
        async with asyncio.timeout(22):
            return await dispatch(message, settings)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        # No stack traces, paths or provider details on either wire.
        return error(
            -32603, "Service unavailable", message.get("id") if isinstance(message, dict) else None
        )


def allowed_origin(request: Request, settings):
    origins = request.headers.getlist("origin")
    if not origins:
        return True
    if len(origins) != 1:
        return False
    origin = origins[0]
    if origin == PUBLIC_ORIGIN or origin in settings.origins:
        return True
    # Direct local browsers may use any development port. Do not trust a Host
    # header alone, or forwarded hosts supplied by arbitrary clients.
    try:
        parts = urlsplit(origin)
        return (
            parts.hostname in {"127.0.0.1", "localhost", "::1"}
            and parts.scheme in {"http", "https"}
            and origin == str(request.base_url).rstrip("/")
        )
    except ValueError:
        return False


async def http_transport(request: Request, settings):
    if not allowed_origin(request, settings):
        return Response(status_code=403)
    if request.method == "GET":
        return Response(status_code=405, headers={"Allow": "POST"})
    if request.headers.get("mcp-protocol-version", PROTOCOLS[0]) not in PROTOCOLS:
        return JSONResponse(error(-32600, "Unsupported protocol version"), status_code=400)
    if (
        request.headers.get("content-type", "").partition(";")[0].strip().lower()
        != "application/json"
    ):
        return JSONResponse(error(-32600, "Expected JSON"), status_code=415)
    reply = await handle(await request.body(), settings)
    if reply is None:
        return Response(status_code=202)
    return JSONResponse(reply, headers={"Cache-Control": "no-store"})


async def stdio():
    from services.api.main import Settings

    settings = Settings.from_env()
    stream = sys.stdin.buffer
    while line := stream.readline(BODY_LIMIT + 2):
        if len(line.rstrip(b"\r\n")) > BODY_LIMIT:
            while line and not line.endswith(b"\n"):
                line = stream.readline(BODY_LIMIT + 2)
            reply = error(-32600, "Message too large")
        else:
            reply = await handle(line.rstrip(b"\r\n"), settings)
        if reply is not None:
            sys.stdout.buffer.write(encode(reply).encode("utf-8") + b"\n")
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    asyncio.run(stdio())
