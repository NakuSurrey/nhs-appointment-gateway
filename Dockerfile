# =============================================================
# NHS Appointment Gateway — API Dockerfile
# =============================================================
# Building a container image for the FastAPI backend.
#
# The flow:
#   Step 1 → start from a slim Python base image (small, secure)
#   Step 2 → copy requirements.txt and install dependencies
#   Step 3 → copy the application code
#   Step 4 → expose port 8000
#   Step 5 → start the uvicorn server
# =============================================================

# using Python 3.11 slim as the base — small image, fewer vulnerabilities
FROM python:3.11-slim

# setting the working directory inside the container
WORKDIR /app

# preventing Python from writing .pyc files and buffering stdout
# unbuffered output is important for Docker logs — logs appear immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# installing system dependencies needed by psycopg2
# libpq-dev is the PostgreSQL client library
# gcc is needed to compile psycopg2 from source
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc && \
    rm -rf /var/lib/apt/lists/*

# copying requirements first — Docker caches this layer
# so if requirements.txt has not changed, Docker skips reinstalling
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copying the rest of the application code
COPY . .

# exposing port 8000 — this is the port uvicorn listens on
EXPOSE 8000

# health check — Docker can restart the container if this fails
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import requests; r = requests.get('http://localhost:' + __import__('os').environ.get('API_PORT', '8000') + '/health'); r.raise_for_status()" || exit 1

# starting the uvicorn server
# host 0.0.0.0 means accept connections from any IP (required inside Docker)
# workers 1 is fine for demo — increase for production
# port is overridden by docker-compose command, this is the default fallback
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
