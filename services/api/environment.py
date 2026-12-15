"""Read the supported local settings without executing shell code."""

import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
LOCAL_SETTINGS = frozenset(
    {
        "ADVISORY_AI_MODE",
        "BIND_HOST",
        "CORS_ORIGINS",
        "MET_CONTACT",
        "MET_TERMS_ACCEPTED",
        "OLLAMA_MODEL",
        "OLLAMA_URL",
        "PORT",
        "WEATHER_ENABLED",
    }
)


def load_local_env():
    try:
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        key, separator, value = line.partition("=")
        key = key.strip()
        if separator and key in LOCAL_SETTINGS:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            os.environ.setdefault(key, value)
