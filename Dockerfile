FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE vibeai_mit_mcp.py /app/
COPY benchmarks /app/benchmarks
COPY panel-forge /app/panel-forge

RUN pip install --no-cache-dir . && \
    useradd -u 10001 -m -s /usr/sbin/nologin appuser && \
    chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["vibeai-mit-mcp"]
