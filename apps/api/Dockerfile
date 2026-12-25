FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv

# Sem root: uma falha na API não vira controle do container.
RUN useradd --create-home --uid 1000 app
WORKDIR /app
RUN chown app:app /app
USER app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY --chown=app:app pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY --chown=app:app . .
RUN uv sync --frozen

EXPOSE 8000
CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"]
