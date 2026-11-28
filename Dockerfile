# Copyright 2025 Timandes White

FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim
WORKDIR /app
COPY . .
RUN uv sync --frozen
# Verify that prometheus-client is installed
RUN uv run python -c "import prometheus_client; print('prometheus_client imported successfully')"
EXPOSE 9100
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9100/metrics', timeout=5).close()"]
CMD ["sh", "-c", "uv run python main.py --host \"${FNOS_HOST:-127.0.0.1:5666}\" --user \"${FNOS_USER:-admin}\" --password \"${FNOS_PASSWORD:-admin}\" --port 9100 --log-level \"${FNOS_LOG_LEVEL:-INFO}\""]
