# Granite MaaS Integration - Technical Overview

**For: Principal Red Hat Architect**  
**Date:** November 3, 2025  
**Model:** Granite 3.3 8B Instruct via Red Hat MaaS

## Executive Summary

This application integrates with Red Hat's Granite 3.3 8B Instruct model through a Model as a Service (MaaS) endpoint. The integration follows OpenAI-compatible API patterns and implements best practices for containerized LLM deployments.

## Architecture

### Components

1. **FastAPI Backend** (`app/main.py`)
   - Handles user requests
   - Orchestrates RAG pipeline and LLM calls
   - Returns answers with source citations

2. **LiteMAASClient** (`app/litemaas_client.py`)
   - Abstraction layer for MaaS API
   - Supports both `/v1/completions` and `/v1/chat/completions` endpoints
   - Implements mock mode for testing
   - Graceful error handling with debug output

3. **RAG Pipeline** (`app/rag.py`)
   - Document ingestion from `docs/` directory
   - Vector storage in Qdrant
   - FastEmbed for embeddings (sentence-transformers/all-MiniLM-L6-v2)
   - Semantic search for context retrieval

4. **Vector Database** (Qdrant)
   - Stores document embeddings
   - Efficient similarity search
   - Runs in separate container

## MaaS Integration Details

### Endpoint Configuration

**Production MaaS Endpoint:**
```
https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
```

**Model:** `granite-3-3-8b-instruct`

### API Format

The integration uses the `/v1/completions` endpoint by default (as per the MaaS example):

```python
{
    "model": "granite-3-3-8b-instruct",
    "prompt": "formatted_prompt_here",
    "max_tokens": 512,
    "temperature": 0.3
}
```

**Authentication:** Bearer token via `Authorization` header

### Response Handling

The client handles both response formats:
1. Standard completions: `data["choices"][0]["text"]`
2. Chat-style completions: `data["choices"][0]["message"]["content"]`

This flexibility ensures compatibility across different MaaS endpoint configurations.

### Prompt Engineering

The application constructs prompts by:
1. Formatting multi-turn conversations into a single prompt string
2. Including role prefixes (System:/User:/Assistant:)
3. Appending retrieved document context
4. Adding the system prompt with instructions

Example prompt structure:
```
System: You are the Open Source Mentor Bot. You answer beginner questions...

User: Question: What is open source?

Context from docs:
{retrieved_chunks_here}

Answer clearly. If context lacks an answer, say so.
```

## Configuration Management

### Environment Variables

All configuration is externalized via environment variables (12-factor app pattern):

**Required:**
- `LITEMAAS_BASE_URL` - MaaS endpoint URL
- `LITEMAAS_API_KEY` - API key for authentication

**Optional (with defaults):**
- `LITEMAAS_MODEL` (default: `granite-3-3-8b-instruct`)
- `LITEMAAS_TEMPERATURE` (default: `0.3`)
- `LITEMAAS_MAX_TOKENS` (default: `512`)
- `LITEMAAS_USE_CHAT` (default: `0` - uses completions endpoint)
- `LITEMAAS_MOCK` (default: `0` - set to `1` for testing)

### Configuration Files

1. **`env.template`** - Template with all variables documented
2. **`.env`** - User's actual configuration (gitignored)
3. **`podman-compose.yml`** - Passes env vars to containers

## Security Considerations

### Implemented Safeguards

1. **API Key Protection**
   - Never logged or exposed in responses
   - Masked in debug output (shows only first 6 characters)
   - Excluded from version control via `.gitignore`

2. **Input Validation**
   - User messages validated on server side
   - Empty/invalid requests rejected with 400 status

3. **Error Handling**
   - Sensitive information excluded from error messages
   - Debug info provided without exposing secrets
   - Graceful degradation on LLM failures

4. **Network Security**
   - HTTPS enforced for MaaS endpoint
   - TLS verification enabled by default
   - Container network isolation via Podman

### Best Practices for Production

1. **Use Secrets Management**
   - Kubernetes Secrets
   - HashiCorp Vault
   - Red Hat OpenShift secrets

2. **Implement Rate Limiting**
   - Protect against API quota exhaustion
   - Prevent abuse of the service

3. **Add Content Filtering**
   - Validate user inputs for prompt injection
   - Filter potentially harmful outputs

4. **Enable Monitoring**
   - Track LLM latency and error rates
   - Alert on authentication failures
   - Log request patterns (not content)

## Container Architecture

### Image Structure

```
mentor-bot:latest
├── Python 3.11 base (UBI or official Python)
├── Application code (/app)
│   ├── main.py
│   ├── rag.py
│   ├── litemaas_client.py
│   └── static/ (UI)
├── Dependencies (requirements.txt)
│   ├── FastAPI + Uvicorn
│   ├── Qdrant client + FastEmbed
│   ├── Requests (for MaaS calls)
│   └── Optional: Docling (PDF/DOCX)
└── Documentation (/app/docs)
```

### Podman Compose Services

```yaml
services:
  qdrant:
    image: qdrant/qdrant:v1.9.1
    ports: 6333:6333
    volumes: qdrant_data
    
  app:
    build: .
    depends_on: qdrant
    ports: 18089:8080
    environment: (from .env)
```

### Resource Considerations

**Typical Resource Usage:**
- CPU: 0.5-2 cores (depends on concurrent requests)
- Memory: 2-4 GB (embedding model + FastAPI)
- Storage: ~500MB image + vector DB data

**Qdrant:**
- Memory: ~500MB + vector data
- Storage: Depends on document corpus size

## Development Workflow

### Local Development

```bash
# 1. Setup
make setup-env
# Edit .env with API key

# 2. Test MaaS connection
make test-maas

# 3. Run with containers
make run

# 4. View logs
make logs

# 5. Stop
make stop
```

### Testing Strategy

1. **Unit Tests** (`tests/test_smoke.py`)
   - Mock mode enabled (`LITEMAAS_MOCK=1`)
   - Qdrant disabled (`DISABLE_QDRANT=1`)
   - Fast execution (~2 seconds)

2. **Integration Testing**
   - Use `test_maas_connection.py` to verify MaaS connectivity
   - Use `granite_cli.py` for prompt testing

3. **End-to-End Testing**
   - Full stack with Qdrant + MaaS
   - Test via Web UI or API

## Helper Tools

### 1. MaaS Connection Test (`test_maas_connection.py`)

**Purpose:** Validate configuration before deployment

**Features:**
- Checks environment variables
- Tests authentication
- Sends test prompt
- Displays response

**Usage:**
```bash
make test-maas
```

### 2. Granite CLI (`granite_cli.py`)

**Purpose:** Interactive testing and debugging

**Features:**
- Command-line interface to Granite
- Adjustable parameters (temp, max_tokens)
- Verbose mode for debugging
- JSON output for scripting

**Usage:**
```bash
python3 granite_cli.py "Your question" --verbose
```

## Performance Characteristics

### Latency Breakdown

Typical request flow (end-to-end):

1. **User request → FastAPI:** ~10ms
2. **Vector search (Qdrant):** 50-200ms (depends on corpus size)
3. **LLM inference (MaaS):** 2-15 seconds (main bottleneck)
4. **Response formatting:** ~10ms

**Total:** ~2-15 seconds (dominated by LLM inference)

### Optimization Strategies

1. **Reduce LLM Latency**
   - Lower `max_tokens` (faster generation)
   - Shorter prompts (less processing)
   - Set `temperature=0` for deterministic output

2. **Improve Retrieval Speed**
   - Limit `top_k` in vector search
   - Pre-filter by metadata
   - Optimize chunk size (current: 800 chars)

3. **Caching** (Future Enhancement)
   - Cache frequent queries
   - Store common responses
   - Use Redis for distributed cache

## Observability

### Current Implementation

1. **Health Endpoint** (`/health`)
   - Reports Qdrant status
   - Shows collection info
   - Indicates vector count

2. **Debug Output**
   - Every `/api/ask` response includes debug metadata
   - Shows retrieval stats
   - Reveals LLM request parameters (sanitized)

3. **Logging**
   - FastAPI access logs
   - Error logging with context
   - Startup initialization logs

### Recommended Production Enhancements

1. **Structured Logging**
   - JSON format for parsing
   - Include request IDs
   - Correlation IDs for distributed tracing

2. **Metrics**
   - Prometheus exporters
   - Track request rate, latency, errors
   - LLM-specific metrics (tokens, temperature)

3. **Tracing**
   - OpenTelemetry instrumentation
   - Span per RAG pipeline stage
   - Track MaaS calls separately

4. **Alerting**
   - MaaS authentication failures
   - High error rates
   - Latency SLO violations

## Deployment Patterns

### Hackathon/Demo Environment

```bash
# Build and push
make build
make push

# On server
export LITEMAAS_BASE_URL=https://...
export LITEMAAS_API_KEY=your_key
make run
```

### OpenShift Deployment

**Considerations:**
1. Use `oc create secret` for API key
2. Deploy Qdrant as StatefulSet
3. Use Routes for external access
4. Set resource limits/requests
5. Enable horizontal pod autoscaling (HPA) for app pods

**Example resource limits:**
```yaml
resources:
  requests:
    memory: "2Gi"
    cpu: "500m"
  limits:
    memory: "4Gi"
    cpu: "2000m"
```

### Production Checklist

- [ ] API key in secrets manager (not env vars)
- [ ] TLS/HTTPS enabled for app endpoint
- [ ] Resource limits configured
- [ ] Persistent volumes for Qdrant
- [ ] Backups configured for vector DB
- [ ] Monitoring and alerting active
- [ ] Rate limiting implemented
- [ ] Content filtering enabled
- [ ] Log aggregation configured
- [ ] Runbook documented

## Troubleshooting Guide

### Common Issues

#### 1. "LLM error 401 Unauthorized"

**Cause:** Invalid or missing API key

**Solution:**
```bash
# Verify .env has correct key
cat .env | grep LITEMAAS_API_KEY

# Test with test script
make test-maas

# Check there are no extra spaces/quotes in .env
```

#### 2. "LLM error 404 Not Found"

**Cause:** Incorrect endpoint URL

**Solution:**
- Verify `LITEMAAS_BASE_URL` includes full URL with port
- Ensure no trailing slashes
- Check `LITEMAAS_USE_CHAT` setting matches endpoint capabilities

#### 3. Empty or Generic Responses

**Cause:** Poor context retrieval or low temperature

**Solution:**
- Check health endpoint shows vectors ingested
- Try increasing `LITEMAAS_TEMPERATURE` (0.3 → 0.7)
- Verify documents exist in `docs/` directory
- Manually trigger ingestion: `curl -X POST http://localhost:18089/api/ingest`

#### 4. Timeout Errors

**Cause:** Slow MaaS response or network issues

**Solution:**
- Reduce `LITEMAAS_MAX_TOKENS`
- Check network connectivity to MaaS endpoint
- Verify firewall/proxy settings
- Consider increasing timeout (currently 60s)

#### 5. "collection_exists: false"

**Cause:** Qdrant not initialized or connectivity issues

**Solution:**
```bash
# Check Qdrant is running
podman ps | grep qdrant

# Check logs
make logs

# Wait for auto-ingestion (happens on startup)
# Or manually trigger
curl -X POST http://localhost:18089/api/ingest
```

## References

### Code Files

- `app/litemaas_client.py` - MaaS client implementation
- `app/rag.py` - RAG pipeline with Qdrant
- `app/main.py` - FastAPI app and endpoints
- `test_maas_connection.py` - Connection test utility
- `granite_cli.py` - Command-line query tool

### Documentation

- `README.md` - Project overview
- `QUICKSTART_GRANITE.md` - Step-by-step setup guide
- `docs/litemaas_reference.md` - Detailed MaaS API reference
- `docs/architecture_overview.md` - System architecture
- `env.template` - Configuration template

### External Resources

- Red Hat OpenShift AI Services: https://www.redhat.com/en/technologies/cloud-computing/openshift/openshift-ai
- Granite Models: https://www.ibm.com/granite
- Qdrant Vector Database: https://qdrant.tech/
- FastEmbed: https://github.com/qdrant/fastembed

## Summary

This application successfully integrates Red Hat's Granite 3.3 8B Instruct model via MaaS, following cloud-native best practices:

✅ **OpenAI-compatible API** - Easy to swap LLM backends  
✅ **Containerized** - Podman/Docker ready  
✅ **Configurable** - Externalized configuration via env vars  
✅ **Secure** - API keys protected, input validated  
✅ **Observable** - Health checks, debug output, logs  
✅ **Testable** - Mock mode, connection tests, CLI tools  
✅ **Production-ready** - Error handling, timeouts, graceful degradation  

The architecture is modular, maintainable, and ready for deployment in Red Hat OpenShift or similar container platforms.
