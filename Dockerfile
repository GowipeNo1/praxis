# Praxis cloud serving gateway (ADR-0006) — stateless MCP over HTTP/SSE.
# Serves a pushed, hash-sealed brain from a content-addressed filesystem store.
# The gateway runs NO inference and never sees a raw repo — only sealed artifacts.
#
# 3.14 is pinned deliberately: the store's safe tar extraction uses
# `extractall(filter="data")` (3.12+), and the project runs on 3.14.
FROM python:3.14-slim

WORKDIR /app

# Install the package (+ its deps) in its own layer for build caching.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .

# Run unprivileged; blob store lives on a mounted volume at /data.
RUN useradd --create-home --uid 10001 praxis \
    && mkdir -p /data && chown praxis:praxis /data
USER praxis

ENV PRAXIS_CLOUD_STORE=/data \
    PRAXIS_CLOUD_HOST=0.0.0.0 \
    PRAXIS_CLOUD_PORT=8899
# PRAXIS_CLOUD_TOKEN is provided at run time (never baked into the image).

EXPOSE 8899
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8899/health', timeout=3)"]

CMD ["python", "-m", "praxis.cloud.gateway"]
