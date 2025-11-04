## Implementation Guide

This guide explains how to configure, extend, and work on the mentor-bot codebase.

### 1) Prerequisites
- Python 3.11 (local dev optional; containers recommended)
- Podman or Docker + Compose
- Access to a Qdrant instance (compose provides one)
- LiteMAAS API key and base URL (OpenAI-compatible chat completions)

### 2) Project Layout
- `app/main.py` → FastAPI app, endpoints, UI serving, upload queueing
- `app/rag.py` → RAG pipeline (FastEmbed + Qdrant), chunking/embedding/retrieval
- `app/litemaas_client.py` → LiteMAAS client with retries and connection pooling
- `app/worker.py` → background ingestion worker (Docling/RapidOCR)
- `app/static/` → UI (HTML/CSS/JS) with debug panel and upload UI
- `docs/` → documentation

### 3) Configuration (env vars)
- App
  - `APP_PORT` (default `8080`)
  - `AUTO_INGEST` (`1` to auto-ingest bundled docs on start)
  - `UPLOADS_DIR` (default `/data/uploads`)
  - `CORS_ORIGINS` (comma-separated, `*` for all)
- Qdrant
  - `QDRANT_HOST` (default `qdrant` in compose)
  - `QDRANT_PORT` (default `6333`)
- LLM (LiteMAAS)
  - `LITEMAAS_BASE_URL` (e.g., `https://litellm-.../v1` or root; client adds path)
  - `LITEMAAS_API_KEY` (do not commit)
  - `LITEMAAS_MODEL` (default `Llama-4-Scout-17B-16E-W4A16`)
  - `LITEMAAS_USE_CHAT` (`1` uses `/v1/chat/completions`)
- Worker
  - `WORKER_POLL_INTERVAL` (seconds, default `1.0`)
  - `WORKER_MAX_CONCURRENCY` (future use; currently processes 1 at a time)
- Upload limits
  - `MAX_UPLOAD_FILES` (default 5)
  - `MAX_UPLOAD_SIZE` (bytes, default 20MB)
  - `ALLOWED_UPLOAD_EXT` (default `.md,.txt,.pdf,.docx`)

### 4) Namespaces (multi-team isolation)
- Namespace = subdomain prefix, extracted from `Host` header (`demo.example` → `demo`)
- All vectors stored in one collection with payload `{ namespace: <ns> }`
- Retrieval uses a Qdrant payload filter for isolation per team

### 5) RAG Pipeline
- Embeddings: FastEmbed (`sentence-transformers/all-MiniLM-L6-v2`)
- Chunking: fixed-size, overlap (see `rag.py`), includes `source` and `chunk` index
- Qdrant IDs: deterministic UUID derived from content hash (stability; avoids int range issues)
- Retrieval: cosine similarity search with `namespace` filter

### 6) API Endpoints
- `GET /` → SPA UI (chat + debug + upload)
- `GET /health` → healthcheck
- `POST /api/ask` → body `{ question: string }` → returns `{ answer, sources, debug }`
- `POST /api/upload` → multipart form `files[]`, validates and enqueues job
- `GET /api/upload/status?jobId=...` → job JSON `{ status, report?, error? }`
- `POST /api/clear-namespace` → clears vectors for current namespace

### 7) Ingestion Worker
- Watches `/data/uploads/jobs/*.json`
- For each job:
  - Reads inbox files under `/data/uploads/inbox/<namespace>/<jobId>/`
  - Extracts text via Docling (pdf/docx) or plain read (md/txt)
  - Calls `rag.ingest_texts(items, namespace)` → embeds and upserts
  - Writes status and cleans up originals

### 8) Local Development
- Run Qdrant + services via compose
- Use mock LLM by setting `LITEMAAS_MOCK=1` (optional)
- Frontend edits in `app/static/` auto-serve; hot-reload via `uvicorn` can be enabled locally

### 9) Performance
- CPU-only by default; thread counts limited to avoid oversubscription
- Blocking Qdrant calls offloaded via `run_in_executor` in async paths
- Connection pooling for LLM via `requests.Session`

### 10) Security & Hygiene
- Never commit API keys; store them in `.env` on the server
- Validate file types/sizes; originals are discarded after ingestion
- CORS should be restricted in production

### 11) Extensibility
- Add sources: extend `docs/` or upload via UI; worker will ingest
- Swap embedder: wrap new encoder in `rag.py` and adjust vector size/collection config
- Swap LLM: update `litemaas_client.py` for different base URL or model

### 12) Testing
- `tests/test_smoke.py` provides a minimal smoke test
- Suggested: add integration tests for upload→ingestion→retrieval pipeline
