FROM ghcr.io/astral-sh/uv:0.12.23 AS uv
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /srv/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --locked --no-dev
ENV PATH="/srv/apps/api/.venv/bin:$PATH" PYTHONPATH=/srv/apps/api/src PYTHONDONTWRITEBYTECODE=1 HF_HOME=/tmp/huggingface FASTEMBED_CACHE_DIR=/tmp/fastembed_cache
COPY apps/api/alembic.ini ./
COPY apps/api/alembic ./alembic
COPY apps/api/src ./src
COPY fixtures/projects /srv/fixtures/projects
USER nobody
CMD ["uvicorn", "scopesignal.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
