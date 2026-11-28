# Multi-stage Dockerfile for audio-musical-road
# Build stage
FROM python:3.11-slim AS builder

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-dev

# Copy source code
COPY src/ ./src/
COPY examples/ ./examples/
COPY docs/ ./docs/

# Install the package
RUN uv pip install --no-deps -e .

# Runtime stage
FROM python:3.11-slim AS runtime

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

# Set working directory
WORKDIR /app

# Copy from builder
COPY --from=builder /app /app
COPY --from=builder /root/.cache /home/appuser/.cache

# Change ownership
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Set PATH
ENV PATH="/app/.venv/bin:$PATH"

# Default command
ENTRYPOINT ["road"]
CMD ["--help"]