FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir uv==0.11.21 \
    && useradd --create-home --uid 10001 appuser
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY alembic.ini ./
COPY alembic ./alembic
RUN uv sync --frozen --no-dev \
    && chown -R appuser:appuser /app
ENV PATH="/app/.venv/bin:$PATH"
USER appuser
EXPOSE 8080
CMD ["uvicorn", "evidenceops.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
