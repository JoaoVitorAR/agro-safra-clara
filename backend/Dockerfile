FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/opt/talhao
COPY . .
RUN uv sync --locked
CMD ["uv", "run", "--locked", "uvicorn", "talhao_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
