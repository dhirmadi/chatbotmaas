## Architecture Overview

This project is a containerized RAG chatbot designed as an open-source mentor for a hackathon.
It uses a slim FastAPI app for chat+UI and a separate ingestion worker for heavy document parsing (Docling/RapidOCR).
Qdrant stores embeddings; the LLM is provided via LiteMAAS (OpenAI-compatible API).

### Components
- FastAPI app (small)
  - Serves UI and chat endpoints
  - Retrieves chunks from Qdrant filtered by namespace (subdomain)
  - Calls LiteMAAS chat completion API
- Ingestion worker (heavy)
  - Processes uploaded `.md/.txt/.pdf/.docx` in background jobs
  - Uses Docling for rich docs (PDF/DOCX) and basic parsers for MD/TXT
  - Embeds chunks with FastEmbed and upserts to Qdrant (UUID point IDs)
- Qdrant
  - Vector DB, single collection with `namespace` payload key for multi-team isolation
- Traefik (optional)
  - Routes subdomains to the app; subdomain prefix is the content namespace

### Data Flow (RAG)
1) User asks a question in UI → `POST /api/ask`
2) Server builds an embedding for the query (FastEmbed)
3) Qdrant search with filter `namespace == <subdomain>`
4) Top chunks returned → prompt is constructed
5) LLM (LiteMAAS) returns answer → UI renders answer + sources

### Ingestion Flow (On-the-fly)
1) UI → `POST /api/upload` (≤5 files, ≤20MB each)
2) App validates and stores into `/data/uploads/inbox/<namespace>/<jobId>/`
3) App enqueues job JSON to `/data/uploads/jobs/<jobId>.json` and status JSON to `/data/uploads/status/<jobId>.json`
4) Worker polls jobs, extracts text (Docling for pdf/docx, direct read for md/txt)
5) Worker calls `rag.ingest_texts(items, namespace)`
6) Worker writes final status; originals are deleted

### Namespaces
- Namespace derived from subdomain (e.g., `demo.example` → `demo`)
- All vectors tagged with `namespace` payload
- Retrieval uses Qdrant payload filter to isolate content per team

### Key Design Choices
- Two images: keep API small; isolate heavy OCR/ML to worker
- CPU-only by default; threads limited via env to avoid oversubscription
- Deterministic UUID point IDs for Qdrant compatibility
- Background jobs via simple file queue to avoid DB just for the hackathon
- Debug panel in UI for observability (LLM request, retrieved chunks, errors)

### Environment Variables (core)
- App: `APP_PORT`, `AUTO_INGEST`, `UPLOADS_DIR`, `CORS_ORIGINS`
- LLM: `LITEMAAS_BASE_URL`, `LITEMAAS_API_KEY`, `LITEMAAS_MODEL`, `LITEMAAS_USE_CHAT`
- Qdrant: `QDRANT_HOST`, `QDRANT_PORT`
- Worker: `WORKER_POLL_INTERVAL`, `WORKER_MAX_CONCURRENCY`
- Uploads: `MAX_UPLOAD_FILES` (default 5), `MAX_UPLOAD_SIZE` (default 20MB), `ALLOWED_UPLOAD_EXT` (".md,.txt,.pdf,.docx")

### HTTP Endpoints
- `GET /` → UI
- `GET /health` → health probe
- `POST /api/ask` → chat question (uses namespace from Host)
- `POST /api/upload` → enqueue upload job (≤5 files)
- `GET /api/upload/status?jobId=...` → job status
- `POST /api/clear-namespace` → delete vectors for current namespace

### Security Notes (hackathon-scoped)
- Secrets via env vars; do not commit tokens
- CORS configurable; set allowed origins in production
- Minimal user data stored; uploaded originals deleted after ingestion

### Images
- `mentor-bot-app`: Small API+UI image
- `mentor-bot-worker`: Heavy OCR/Docling worker, optimized with headless OpenCV, build deps purged
- `qdrant`: Upstream image (optionally mirrored)
