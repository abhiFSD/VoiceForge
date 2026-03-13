# ─── VoiceForge Backend — Production Dockerfile ───────────────────────────────
# Multi-stage build: builder → runtime
# Supports CPU-only (default) and CUDA GPU via build arg

ARG PYTHON_VERSION=3.11
ARG CUDA_ENABLED=false

# ─── Stage 1: Builder ─────────────────────────────────────────────────────────
FROM python:${PYTHON_VERSION}-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir --user -r requirements.txt

# ─── Stage 2: Runtime ─────────────────────────────────────────────────────────
FROM python:${PYTHON_VERSION}-slim AS runtime

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # ffmpeg for audio conversion
    ffmpeg \
    # Needed by some audio libs
    libsndfile1 \
    # Timezone data for get_current_time tool
    tzdata \
    # Health check
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd --gid 1000 voiceforge && \
    useradd --uid 1000 --gid voiceforge --shell /bin/bash --create-home voiceforge

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /root/.local /home/voiceforge/.local
ENV PATH=/home/voiceforge/.local/bin:$PATH
ENV PYTHONPATH=/app

# Copy application source
COPY --chown=voiceforge:voiceforge . .

# Create logs directory
RUN mkdir -p /app/logs && chown voiceforge:voiceforge /app/logs

# Whisper model cache directory (mount as volume to persist model downloads)
RUN mkdir -p /home/voiceforge/.cache/whisper && \
    chown -R voiceforge:voiceforge /home/voiceforge/.cache

# Switch to non-root user
USER voiceforge

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

# Expose port
EXPOSE 8000

# Environment defaults (override via docker run -e or docker-compose)
ENV HOST=0.0.0.0 \
    PORT=8000 \
    LOG_LEVEL=INFO \
    LOG_FORMAT=json \
    WHISPER_MODEL=base \
    WHISPER_DEVICE=cpu \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Run the server
CMD ["python", "-m", "uvicorn", "main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--log-config", "/dev/null", \
     "--no-access-log"]
