"""Single-worker server for the built application and its in-process rate limits."""

import os
from ipaddress import ip_address

import uvicorn

from services.api.admission import azure_ingress_enabled
from services.api.environment import load_local_env


def server_config():
    load_local_env()
    azure_ingress_enabled()
    peers = os.environ.get("TRUSTED_PROXY_IPS", "").strip()
    trusted = [str(ip_address(peer.strip())) for peer in peers.split(",")] if peers else []
    return uvicorn.Config(
        "services.api.main:app",
        host=os.environ.get("BIND_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8765")),
        workers=1,
        access_log=False,
        proxy_headers=bool(trusted),
        forwarded_allow_ips=trusted,
    )


if __name__ == "__main__":
    uvicorn.Server(server_config()).run()
