ARG PYTHON=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14

# BUILDER

FROM ${PYTHON} AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1

COPY pyproject.toml uv.lock README.md* ./

RUN uv sync --frozen --no-cache --no-install-project

COPY src/ ./src/

RUN uv sync --frozen --no-cache

# FINALE

FROM ${PYTHON} AS finale

ARG UID=10001
ARG GID=10001


RUN groupadd -r -g ${GID} forecast_group && \
    useradd -r -u ${UID} -g forecast_group -M -s /usr/sbin/nologin forecast_user

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY src/ ./src
COPY alembic.ini ./
COPY --chown=${UID}:${GID} migrations ./migrations

ENV PATH="/app/.venv/bin:$PATH"

USER ${UID}:${GID}

CMD ["uvicorn", "clima.api.main:app", "--reload", "--host", "0.0.0.0" ,"--port", "8000"]