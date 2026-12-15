"""Bound the work and body buffering of public write endpoints before routing."""

import asyncio
import math
import os
import uuid
from collections import deque
from ipaddress import IPv6Address, ip_address, ip_network
from time import monotonic

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

BODY_LIMIT = 64 * 1024
BODY_TIMEOUT = 6
WINDOW = 60
CLIENT_LIMIT = 10
APP_LIMIT = 30
REQUEST_SLOTS = 2
PROTECTED_POSTS = {
    "/mcp",
    "/api/v1/analyze",
    "/api/v1/assistant",
    "/api/v1/crop-health",
    "/api/v1/inputs/guide",
}


def azure_ingress_enabled():
    mode = os.getenv("AZURE_INGRESS_CLIENT_IP", "false")
    if mode not in {"true", "false"}:
        raise ValueError("AZURE_INGRESS_CLIENT_IP must be true or false")
    if mode == "true" and os.getenv("TRUSTED_PROXY_IPS", "").strip():
        raise ValueError("Azure client identification requires TRUSTED_PROXY_IPS to be empty")
    return mode == "true"


def request_error(status, code, headers=None):
    messages = {
        "invalid_length": "অনুরোধটি সঠিক নয়।",
        "invalid_client": "অনুরোধটি সঠিক নয়।",
        "body_timeout": "অনুরোধটি পাঠাতে বেশি সময় লেগেছে। আবার চেষ্টা করুন।",
        "too_large": "অনুরোধটি আকারের সীমা ছাড়িয়েছে।",
        "uploads_disabled": "এই সেবায় ফাইল বা ছবি আপলোড করা যায় না।",
        "busy": "এখন সেবা ব্যস্ত। একটু পরে আবার চেষ্টা করুন।",
        "unavailable": "পরামর্শ সেবা পাওয়া যাচ্ছে না। একটু পরে চেষ্টা করুন।",
    }
    return JSONResponse(
        {
            "request_id": str(uuid.uuid4()),
            "error": {
                "code": code,
                "message_bn": messages.get(
                    code, "তথ্যগুলো যাচাই করুন। সমর্থিত ফসল, জেলা ও বৃদ্ধির ধাপ বেছে নিন; পর্যবেক্ষণ ঐচ্ছিক।"
                ),
            },
        },
        status,
        headers=headers,
    )


def azure_client_key(headers: Headers):
    # Azure appends its address at the right. The prefix is caller-controlled.
    forwarded = headers.getlist("x-forwarded-for")
    if len(forwarded) != 1:
        raise ValueError("Expected one forwarded address chain")
    tail = forwarded[0].rsplit(",", 1)[-1].strip()
    if "%" in tail:
        raise ValueError("Scoped IPv6 addresses are unsupported")
    address = ip_address(tail)
    if isinstance(address, IPv6Address):
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ip_network((address, 64), strict=False))
    return str(address)


class AdvisoryAdmission:
    def __init__(self, app: ASGIApp, azure_ingress: bool):
        self.app = app
        self.azure_ingress = azure_ingress
        # The global cap also bounds memory for client buckets.
        self.attempts = deque()
        self.clients = {}
        self.in_flight = 0

    def admit(self, client):
        now = monotonic()
        while self.attempts and self.attempts[0][0] <= now - WINDOW:
            _, expired_client = self.attempts.popleft()
            history = self.clients[expired_client]
            history.popleft()
            if not history:
                del self.clients[expired_client]

        history = self.clients.get(client, ())
        next_at = now
        if len(history) >= CLIENT_LIMIT:
            next_at = history[0] + WINDOW
        if len(self.attempts) >= APP_LIMIT:
            next_at = max(next_at, self.attempts[0][0] + WINDOW)
        if next_at > now:
            return math.ceil(next_at - now)
        if self.in_flight >= REQUEST_SLOTS:
            return 1

        self.attempts.append((now, client))
        self.clients.setdefault(client, deque()).append(now)
        self.in_flight += 1
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] not in PROTECTED_POSTS
        ):
            return await self.app(scope, receive, send)

        headers = Headers(scope=scope)
        try:
            client = (
                azure_client_key(headers)
                if self.azure_ingress
                else (scope.get("client") or ("unknown",))[0]
            )
        except ValueError:
            return await request_error(400, "invalid_client")(scope, receive, send)

        delay = self.admit(client)
        if delay is not None:
            return await request_error(429, "busy", {"Retry-After": str(delay)})(
                scope, receive, send
            )
        try:
            await self.receive_body(scope, receive, send, headers)
        finally:
            self.in_flight -= 1

    async def receive_body(self, scope, receive, send, headers):
        lengths = headers.getlist("content-length")
        if lengths and (
            len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdecimal()
        ):
            return await request_error(400, "invalid_length")(scope, receive, send)
        if lengths:
            # Limit the digits before converting to avoid integer parser limits.
            length = lengths[0].lstrip("0") or "0"
            if len(length) > len(str(BODY_LIMIT)) or int(length) > BODY_LIMIT:
                return await request_error(413, "too_large")(scope, receive, send)

        body = bytearray()
        too_large = False
        try:
            async with asyncio.timeout(BODY_TIMEOUT):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > BODY_LIMIT:
                        too_large = True
                        break
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            return await request_error(408, "body_timeout")(scope, receive, send)
        if too_large:
            return await request_error(413, "too_large")(scope, receive, send)

        first = True

        async def replay():
            nonlocal first
            if first:
                first = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
