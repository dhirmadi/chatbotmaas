## Troubleshooting & Operations

This guide captures known issues, fixes, and day-2 ops.

### 1) Logs
- App: `podman-compose logs -f app`
- Worker: `podman-compose logs -f worker`
- Qdrant: `podman-compose logs -f qdrant`

### 2) Health & Basic Checks
- App health: `curl -sf http://localhost:18089/health`
- Qdrant ready: `curl -sf http://localhost:6333/collections`
- LLM env vars set: check `.env` values for `LITEMAAS_BASE_URL`, `LITEMAAS_API_KEY`, `LITEMAAS_MODEL`, `LITEMAAS_USE_CHAT`

### 3) RapidOCR Permission Error (Fixed)
Symptoms:
- Worker logs show `Permission denied: '/usr/local/.../rapidocr/models/FZYTK.TTF'`
- Docling PDF ingestion fails repeatedly

Fix (implemented in image):
- Pre-download font at build time
- `chown -R appuser:appuser /usr/local/lib/python3.11/site-packages/rapidocr/models/`
- Writable cache envs for ML libs

Verification:
```
podman exec <worker-container> ls -la /usr/local/lib/python3.11/site-packages/rapidocr/models/
# Expect appuser ownership and readable files
```

### 4) Qdrant “Bad Request” on upsert
Symptoms:
- Worker logs show `Qdrant upsert failed: 400 Bad Request`
- Followed by dimension mismatch logs

Causes:
- Collection vector size differs from FastEmbed output

Fixes:
- Ensure collection is created consistently (done in `rag.ensure_collection_exists()`)
- Added logging to print expected vs actual vector sizes
- Using UUID point IDs for compatibility

Actions:
- If mismatch persists, clear collection or use a new collection name
- For hackathon: `podman volume rm <compose>_qdrant_data` to reset data

### 5) LLM 502/401/timeout
Symptoms:
- UI debug shows `LLM error: Request failed` and `retrieved_chunks: 0`
- App logs 502 from `/api/ask`

Causes:
- Wrong base URL/path or missing API key
- Model name mismatch

Fixes:
- Defaults use chat endpoint; set `LITEMAAS_USE_CHAT=1`
- Model default `Llama-4-Scout-17B-16E-W4A16`
- Added `Accept: application/json` and retry strategy

Checks:
```
printenv | egrep 'LITEMAAS|MODEL'
```

### 6) Upload limits & file validation
- Max files: 5; Max size: 20MB; Allowed: `.md,.txt,.pdf,.docx`
- Originals are deleted after ingestion; vectors persist
- Status at `GET /api/upload/status?jobId=...`

### 7) Namespace isolation
- Namespace derived from subdomain (e.g., `team1.*` → `team1`)
- Retrieval uses payload filter `namespace == <ns>`
- Reset via `POST /api/clear-namespace`

### 8) Worker footprint optimization
- Headless OpenCV used
- Build toolchain purged after pip install in single layer
- CPU-only with limited threads by env

### 9) Common one-liners
- Tail worker logs: `podman-compose logs -f worker`
- Clear namespace: `curl -X POST http://localhost:18089/api/clear-namespace`
- Reset Qdrant data: `podman volume rm <project>_qdrant_data`
- Check upload jobs: `podman exec <app> ls -la /data/uploads/jobs`

### 10) Support boundaries
- This is a hackathon build; background queue is file-based by design
- For production, consider a durable queue (e.g., Redis) and authz for uploads
