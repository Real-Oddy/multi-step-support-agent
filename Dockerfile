# ─────────────────────────────────────────────────────────────
# Stage 1: Builder — install all Python dependencies
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install only what's needed to compile native extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install \
    --prefix=/install \
    --default-timeout=300 \
    --retries=10 \
    -r requirements.txt

# ─────────────────────────────────────────────────────────────
# Stage 2: Runtime — lean final image
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

WORKDIR /app

# Apply available OpenSSL security patches
RUN apt-get update && \
    apt-get install -y --no-install-recommends --only-upgrade \
        openssl \
        libssl3t64 \
        openssl-provider-legacy \
    && rm -rf /var/lib/apt/lists/*

# Create a dedicated non-root account for the app
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 \
            --gid appgroup \
            --create-home appuser

# Copy installed packages from builder stage
COPY --from=builder /install /usr/local

# Copy application code (respects .dockerignore)
COPY . .

# Configure the database location and create writable runtime-data directories
ENV DB_PATH=/app/data/support_agent.db
RUN mkdir -p logs chroma_store data && \
    chown -R appuser:appgroup logs chroma_store data

# Expose the Streamlit port declared in .streamlit/config.toml
EXPOSE 8504

# Healthcheck — uses stdlib urllib so no extra tools needed
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c \
    "import urllib.request; urllib.request.urlopen('http://localhost:8504/_stcore/health')" \
    || exit 1

# Run the Streamlit app as the non-root user
# Drop root privileges for the runtime process
USER appuser

CMD ["python", "-m", "streamlit", "run", "app.py"]
