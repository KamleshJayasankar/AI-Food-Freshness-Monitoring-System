# Multi-stage Docker build for AI Food Freshness Monitoring API

FROM python:3.12-slim as builder

WORKDIR /app

# Install system build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Final runtime image
FROM python:3.12-slim

WORKDIR /app

# Install runtime library dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder stage
COPY --from=builder /install /usr/local

# Copy backend application source code
COPY backend/ /app/

# Ensure runtime upload directory exists and is writable by non-root users (e.g., HF Spaces UID 1000)
RUN mkdir -p /app/app/uploads && chmod -R 777 /app/app/uploads

# Expose default API port (HF Spaces app_port / Cloud Run / Render inject or map port)
EXPOSE 8000

# Run Alembic migrations (when configured) and start FastAPI via Uvicorn
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
