# OpsDesk Backend - Production Dockerfile
# Multi-stage build for optimized image size

FROM python:3.11-slim as builder

# Set working directory
WORKDIR /app

# Install system dependencies required for Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY . .

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Environment variables (overrideable at runtime)
ENV PYTHONUNBUFFERED=1
ENV DATABASE_URL=${DATABASE_URL:-sqlite:///opsdesk.db}
ENV SECRET_KEY=${SECRET_KEY:-opsdesk-demo-insecure-secret-key-change-in-prod}
ENV PORT=${PORT:-8000}
ENV SEED_ON_START=${SEED_ON_START:-false}

# Expose port
EXPOSE ${PORT}

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT}/health').read()"

# Start command with seed check
CMD if [ "$SEED_ON_START" = "true" ]; then \
      echo "SEED_ON_START=true: Generating seed data..." && \
      python -m opsdesk.seed.generate_seed --reset --fast; \
    fi && \
    echo "Starting OpsDesk backend on port ${PORT}..." && \
    uvicorn opsdesk.backend.app.main:app --host 0.0.0.0 --port ${PORT}
