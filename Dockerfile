# syntax=docker/dockerfile:1
FROM node:22-bookworm-slim@sha256:e9f565d32859f0cbfb52125eafe8be39390f24dac302dc3cdf566e8ba3ab21ee AS frontend
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/index.html apps/web/tsconfig.json apps/web/vite.config.ts ./
COPY apps/web/src/ src/
COPY apps/web/public/ public/
COPY content/ /app/content/
RUN npm run build && test -s dist/.vite/manifest.json

FROM ghcr.io/astral-sh/uv:0.13.1@sha256:4a1f3666816dafadd20ceb71eac9a7d56d7ef30279f7d64048519ab901ada336 AS uv

FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df AS backend
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN uv sync --locked --no-dev --no-cache --python /usr/local/bin/python

FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df AS production
WORKDIR /app
ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
    BIND_HOST=0.0.0.0 PORT=8080 ADVISORY_AI_MODE=auto
COPY --from=backend /app/.venv /app/.venv
COPY --from=frontend /app/apps/web/dist/ apps/web/dist/
COPY services/__init__.py services/__init__.py
COPY services/api/ services/api/
COPY services/mcp/ services/mcp/
COPY ml/__init__.py ml/common.py ml/class_map.json ml/models.lock.json ml/
COPY content/ content/
COPY models/checkpoints/advisory/ models/checkpoints/advisory/
RUN test -s services/mcp/server.py && test -s content/fertilizer_ipm.json \
    && test -s content/health_guidance.json && test -s content/disease_library.json \
    && python -c "from services.mcp.server import TOOLS, RESOURCES; assert len(TOOLS) == 6 and len(RESOURCES) == 2" \
    && python -c "import torch; from zoneinfo import ZoneInfo; from services.api.frontend import verify_frontend; from services.api.local_model import ROOT, verify; assert torch.version.cuda is None and torch.version.hip is None; ZoneInfo('Asia/Dhaka'); verify_frontend(ROOT / 'apps/web/dist'); verify()" \
    && groupadd --gid 10001 foshol \
    && useradd --uid 10001 --gid 10001 --create-home foshol \
    && install -d -o 10001 -g 10001 /app/data/private/met-cache
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/readyz', timeout=3).close()"]
CMD ["python", "-m", "services.api.serve"]
