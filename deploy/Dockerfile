# SDR Lab image: one process serves the interface and the spectrum.
# Build from the repository root: docker compose -f deploy/compose.yml build

# ---- Frontend ----
FROM node:26-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS frontend
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Backend ----
FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 AS backend
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN pip install --no-cache-dir uv==0.14.0
WORKDIR /src/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --locked --no-dev --no-editable

# ---- Runtime ----
FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
# Driver of the RTL-SDR dongle, loaded only when SDRLAB_SOURCE=rtlsdr.
RUN apt-get update && apt-get install -y --no-install-recommends librtlsdr0 \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --no-create-home sdrlab
COPY --from=backend /app/.venv /app/.venv
COPY --from=frontend /src/frontend/dist /app/static
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 SDRLAB_STATIC_DIR=/app/static
WORKDIR /app
USER 10001
EXPOSE 8000
CMD ["python", "-m", "sdrlab"]
