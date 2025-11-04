FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Only minimal OS deps; no OCR or poppler needed for API
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-app.txt ./
RUN pip install --no-cache-dir -r requirements-app.txt

# Copy code and docs
COPY app ./app
COPY docs ./docs

ENV APP_PORT=8080 \
    DOCS_DIR=/app/docs \
    QDRANT_HOST=qdrant \
    QDRANT_PORT=6333 \
    AUTO_INGEST=1 \
    CUDA_VISIBLE_DEVICES= \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    ORT_LOG_SEVERITY_LEVEL=3

# Non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8080
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
