# Stage 1: Builder — install dependencies
FROM python:3.12-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir -U pip

COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir --prefix=/install .

# Stage 2: Runtime
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /install /usr/local

COPY src/ ./src/

RUN groupadd --gid 10001 smtp-tool && \
    useradd --uid 10001 --gid 10001 --create-home smtp-tool && \
    mkdir -p /data/config /data/logs && \
    chown -R 10001:10001 /data && \
    chmod -R 700 /data

ENV SMTP_CONFIG_DIR=/data/config
ENV SMTP_LOG_DIR=/data/logs
ENV LOG_LEVEL=INFO
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

USER 10001:10001

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health_check', timeout=3).close()"]

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--reuse-port", "--workers=1", "--access-logfile=-", "--error-logfile=-", "smtp_tool:create_app()"]
