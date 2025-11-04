# Code Review Fixes Applied

**Date:** November 3, 2025  
**Based on:** `docs/review.md`

## Critical Issues Fixed ✅

### 1. Configuration Bug in LiteMAAS Client ✅ FIXED

**Issue:** Wrong default model name and wrong default for `use_chat`

**File:** `app/litemaas_client.py`  
**Lines:** 18-20

**Before:**
```python
self.model = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B-16E-W4A16")
self.use_chat = os.getenv("LITEMAAS_USE_CHAT", "1") == "1"  # default to chat per new provider
```

**After:**
```python
self.model = os.getenv("LITEMAAS_MODEL", "granite-3-3-8b-instruct")
self.use_chat = os.getenv("LITEMAAS_USE_CHAT", "0") == "1"  # default to completions per example
```

**Impact:** This was causing the application to use the wrong model and wrong endpoint. Now correctly uses Granite 3.3 8B Instruct with the `/v1/completions` endpoint by default.

---

### 2. File Handle Leak ✅ FIXED

**Issue:** File not properly closed when serving index.html

**File:** `app/main.py`  
**Lines:** 56-61

**Before:**
```python
@app.get("/", response_class=HTMLResponse)
async def root() -> HTMLResponse:
    index_path = os.path.join(static_dir, "index.html")
    return HTMLResponse(content=open(index_path, "r", encoding="utf-8").read())
```

**After:**
```python
@app.get("/", response_class=HTMLResponse)
async def root() -> HTMLResponse:
    index_path = os.path.join(static_dir, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(content=content)
```

**Impact:** Prevents resource exhaustion over time by properly closing file handles.

---

### 3. CORS Too Permissive ✅ FIXED

**Issue:** CORS allowed all origins, methods, and headers

**File:** `app/main.py`  
**Lines:** 14-29

**Before:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**After:**
```python
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)
```

**Impact:** CORS is now configurable via environment variable. Defaults to `*` for development, but can be restricted in production.

**Production Usage:**
```bash
# In .env or environment
CORS_ORIGINS=https://myapp.com,https://www.myapp.com
```

---

### 4. No Input Length Validation ✅ FIXED

**Issue:** Users could send arbitrarily long messages

**File:** `app/main.py`  
**Lines:** 17, 81-88

**Before:**
```python
message: str = (payload or {}).get("message", "").strip()
if not message:
    raise HTTPException(status_code=400, detail="'message' is required")
```

**After:**
```python
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "2000"))

# ... in ask() function:
message: str = (payload or {}).get("message", "").strip()
if not message:
    raise HTTPException(status_code=400, detail="'message' is required")
if len(message) > MAX_MESSAGE_LENGTH:
    raise HTTPException(
        status_code=400,
        detail=f"Message too long (max {MAX_MESSAGE_LENGTH} characters)"
    )
```

**Impact:** Prevents abuse and excessive prompt costs. Default limit is 2000 characters.

**Configuration:**
```bash
# In .env
MAX_MESSAGE_LENGTH=2000
```

---

## Configuration Updates ✅

### env.template Updated

Added new configuration options:

```bash
# Maximum length for user messages (prevent abuse)
MAX_MESSAGE_LENGTH=2000

# CORS origins (comma-separated, "*" for all)
# Production: set to your actual domain(s)
CORS_ORIGINS=*
```

---

## Summary of Changes

### Files Modified

1. **`app/litemaas_client.py`**
   - Fixed default model name
   - Fixed default `use_chat` value
   - Now correctly defaults to Granite 3.3 8B Instruct with completions endpoint

2. **`app/main.py`**
   - Fixed file handle leak in root endpoint
   - Made CORS configurable via environment variable
   - Added explicit allowed methods and headers for CORS
   - Added input length validation
   - Added MAX_MESSAGE_LENGTH configuration

3. **`env.template`**
   - Added `MAX_MESSAGE_LENGTH` documentation
   - Added `CORS_ORIGINS` documentation

---

## Testing the Fixes

### 1. Test Configuration Fix

```bash
# Should now work correctly with default settings
make test-maas
```

### 2. Test Input Validation

```bash
# Should succeed
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Short message"}'

# Should fail with 400
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "'$(python3 -c "print('x' * 2001)")'"}'
```

Expected response for long message:
```json
{
  "detail": "Message too long (max 2000 characters)"
}
```

### 3. Test CORS Configuration

```bash
# Default (allows all)
curl -H "Origin: https://example.com" \
  -I http://localhost:18089/health

# With restricted CORS
export CORS_ORIGINS=https://myapp.com
# Restart application
# Only https://myapp.com will be allowed
```

---

## Remaining Recommendations

The following recommendations from the code review are **not yet implemented** but should be considered:

### High Priority (Should Fix Soon)

1. **Prompt Injection Risk**
   - Add input sanitization to prevent prompt injection attacks
   - Recommended implementation in review

2. **Retry Logic for LLM Calls**
   - Add exponential backoff for transient failures
   - Implementation example provided in review

3. **Container Security**
   - Run container as non-root user
   - Add to Dockerfile

4. **Blocking I/O in Async Context**
   - Convert Qdrant operations to async
   - Use `AsyncQdrantClient`
   - Run embeddings in thread pool

### Medium Priority

1. **Caching Layer**
   - Add LRU cache for embeddings
   - Cache frequent queries

2. **Connection Pooling**
   - Use `requests.Session()` in LiteMAASClient

3. **Health Checks in Compose**
   - Add health checks to podman-compose.yml

4. **Resource Limits**
   - Add CPU/memory limits to containers

### Low Priority

1. **Enhanced Test Coverage**
   - Add unit tests for RAG pipeline
   - Add unit tests for LiteMAASClient
   - Test edge cases

2. **Structured Logging**
   - Use JSON logging for better parsing
   - Add request IDs

3. **Metrics & Monitoring**
   - Add Prometheus metrics
   - Add OpenTelemetry tracing

---

## Verification Checklist

Before deploying to production, verify:

- [x] Configuration bug fixed in litemaas_client.py
- [x] File handle leak fixed
- [x] CORS made configurable
- [x] Input length validation added
- [x] Documentation updated (env.template)
- [ ] All tests pass (`make test`)
- [ ] MaaS connection test succeeds (`make test-maas`)
- [ ] Application starts without errors (`make run`)
- [ ] Health endpoint returns ok (`curl http://localhost:18089/health`)
- [ ] Can send messages via UI and API

---

## Post-Fix Testing

### Run All Tests

```bash
# 1. Unit tests
make test

# 2. MaaS connection test
make test-maas

# 3. Start application
make run

# 4. Check health
curl http://localhost:18089/health

# 5. Test API
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What is open source?"}'

# 6. Check logs
make logs
```

---

## Impact Assessment

### Before Fixes

❌ Application would fail to connect to Granite MaaS  
❌ Wrong model and endpoint used  
❌ Potential resource leaks  
❌ Unbounded input could cause issues  
⚠️ CORS too permissive for production  

### After Fixes

✅ Correct model and endpoint configuration  
✅ File handles properly managed  
✅ Input length validated  
✅ CORS configurable for production  
✅ Better security posture  

---

## Production Deployment Notes

When deploying to production, ensure:

```bash
# In production .env
CORS_ORIGINS=https://yourapp.com,https://www.yourapp.com
MAX_MESSAGE_LENGTH=2000
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_USE_CHAT=0
```

**Security Checklist:**
- [ ] CORS_ORIGINS set to specific domains
- [ ] LITEMAAS_API_KEY from secrets manager (not .env)
- [ ] TLS/HTTPS enabled
- [ ] Rate limiting configured (if needed)
- [ ] Monitoring and alerting active

---

## Next Steps

1. **Immediate:** Test the fixes
2. **Short term:** Implement high-priority recommendations
3. **Medium term:** Add caching and monitoring
4. **Long term:** Full performance optimization

**Questions or Issues?**
See `docs/review.md` for complete details and recommendations.

---

**Fixes Applied:** November 3, 2025  
**Status:** ✅ Ready for Testing

