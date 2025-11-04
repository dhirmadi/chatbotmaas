FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps for docling and fastembed may require build tools and fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libglib2.0-0 \
    libgl1 \
    libmagic1 \
    poppler-utils \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download RapidOCR font to avoid runtime permission issues (build-time as root)
RUN python - <<'PY'
import requests, os
url = 'https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.4.0/resources/fonts/FZYTK.TTF'
target = '/usr/local/lib/python3.11/site-packages/rapidocr/models/FZYTK.TTF'
os.makedirs(os.path.dirname(target), exist_ok=True)
try:
    r = requests.get(url, timeout=60)
    if r.status_code == 200:
        with open(target, 'wb') as f:
            f.write(r.content)
        print(f'Downloaded font to {target}')
    else:
        print(f'Font download HTTP {r.status_code}, will retry at runtime')
except Exception as e:
    print(f'Font download failed: {e}. Will retry at runtime')
PY

# Copy code and docs
COPY app ./app
COPY docs ./docs

ENV APP_PORT=8080 \
    DOCS_DIR=/app/docs \
    QDRANT_HOST=qdrant \
    QDRANT_PORT=6333 \
    AUTO_INGEST=1 \
    # Force CPU-only execution and avoid thread oversubscription
    CUDA_VISIBLE_DEVICES= \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    ORT_LOG_SEVERITY_LEVEL=3

# Create user and set up writable directories
# CRITICAL: RapidOCR needs write access to its models directory to verify/update files
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app/.cache/rapidocr /app/.cache/huggingface /app/.cache/torch && \
    chown -R appuser:appuser /app && \
    chown -R appuser:appuser /usr/local/lib/python3.11/site-packages/rapidocr/models/

# Configure cache directories for runtime model downloads
ENV HOME=/app \
    HF_HOME=/app/.cache/huggingface \
    TORCH_HOME=/app/.cache/torch \
    XDG_CACHE_HOME=/app/.cache

USER appuser

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]


