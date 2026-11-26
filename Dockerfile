# syntax=docker/dockerfile:1
FROM python:3.10-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Dependencies first: this layer is rebuilt only when the lockfile changes.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

FROM python:3.10-slim
RUN useradd --system --create-home --uid 1000 app
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
# `app` lives in src/ and is not part of the built wheel (uv_build packages
# genai_svc only), so run from source instead of installing the project.
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
# Config (DATABASE_URL, JWT_SECRET, APP_ENV) comes from env vars at run time.
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
