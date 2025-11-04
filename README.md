# Open Source Mentor Bot

A containerized chatbot that mentors beginners about open source and Red Hat–style collaboration. It uses your local `docs/` as a knowledge base, ingests them with Docling (optional for PDFs) and stores embeddings in Qdrant for retrieval. Inference runs via **Llama 4 Scout 17B** through LiteLLM MaaS. Sexy, fun, and engaging UI included.

> **🚀 Quick Start:** See [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md) for step-by-step setup  
> **⚠️ Provider Update:** Switched to LiteLLM MaaS - see [PROVIDER_UPDATE.md](PROVIDER_UPDATE.md) for details

## Features
- FastAPI backend with health, chat, and ingestion endpoints
- RAG (Retrieval Augmented Generation) with FastEmbed + Qdrant
- **Llama 4 Scout 17B** LLM via LiteLLM MaaS (OpenAI-compatible)
- Supports multiple MaaS providers (configurable)
- Optional Docling ingestion for PDF/DOCX; Markdown/TXT supported out-of-the-box
- Modern chat UI (no external CDNs)
- Podman Compose with Qdrant service
- Mock mode for offline tests

## Quickstart (Local)
```bash
# 1) Create .env from template
make setup-env
# Edit .env with your LITEMAAS_API_KEY

# 2) (Optional) Test MaaS connection
make test-maas

# 3) Run Qdrant + App via Podman Compose
make run

# App will be available at http://localhost:18089
# Health: http://localhost:18089/health
```

**📖 Documentation:**
- [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md) - Step-by-step setup guide
- [PROVIDER_UPDATE.md](PROVIDER_UPDATE.md) - ⚠️ **NEW:** LiteLLM provider update details
- [CHEATSHEET.md](CHEATSHEET.md) - Quick reference for common commands
- [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) - Complete documentation index

### Development without Podman
```bash
# Install Python deps
pip install -r requirements.txt

# Run tests (uses mock mode, no Qdrant or MaaS needed)
pytest -q

# Run locally with mock MaaS
export LITEMAAS_MOCK=1
export DISABLE_QDRANT=1
uvicorn app.main:app --reload --port 8080
```

The app auto-ingests files from `./docs` into Qdrant on startup. You can also trigger manually:
```bash
curl -X POST http://localhost:18089/api/ingest
```

## Configuration

Copy `env.template` to `.env` and configure your environment:

```bash
cp env.template .env
# Edit .env with your actual API key and settings
```

### Key Environment Variables

**MaaS Service Configuration:**
- `LITEMAAS_BASE_URL` - LiteLLM MaaS endpoint (required)
- `LITEMAAS_API_KEY` - Your API key for authentication (required)
- `LITEMAAS_MODEL` - Model name (default: `Llama-4-Scout-17B-16E-W4A16`)
- `LITEMAAS_TEMPERATURE` - Response randomness 0.0-1.0 (default: `0.3`)
- `LITEMAAS_MAX_TOKENS` - Max tokens to generate (default: `512`)
- `LITEMAAS_USE_CHAT` - Use chat endpoint instead of completions (default: `1`)
- `LITEMAAS_MOCK` - Use mock responses for testing (default: `0`)

**Application Settings:**
- `APP_PORT` - Application port (default: `8080`)
- `AUTO_INGEST` - Auto-ingest docs on startup (default: `1`)
- `DOCS_DIR` - Path to documentation directory (default: `/app/docs`)

**Vector Database (Qdrant):**
- `QDRANT_HOST` - Qdrant hostname (default: `qdrant`)
- `QDRANT_PORT` - Qdrant port (default: `6333`)
- `QDRANT_COLLECTION` - Collection name (default: `mentor_docs`)
- `DISABLE_QDRANT` - Bypass vector DB for tests (default: `0`)
- `EMBEDDING_MODEL` - Embedding model (default: `sentence-transformers/all-MiniLM-L6-v2`)

See `docs/litemaas_reference.md` for detailed MaaS configuration examples.

## Deploy to Hackathon Environment
This repo includes `podman-compose.yml`. Typical steps:
```bash
export REGISTRY=registry.192.168.1.117.sslip.io
export IMAGE=$REGISTRY/demo/mentor-bot:latest

# Build and tag
podman build -t mentor-bot:latest .
podman tag mentor-bot:latest $IMAGE

# Login and push
podman login $REGISTRY
podman push $IMAGE

# On server (e.g., /srv/containers/teamX)
export TEAM_HOST=teamX.192.168.1.117.sslip.io
export LITEMAAS_BASE_URL=http://litemaas:8000
export LITEMAAS_API_KEY=your_key_if_needed
podman-compose pull
podman-compose up -d
```
The app listens on container port `8080` and is mapped to `18089` in `podman-compose.yml`. Traefik labels are included; set `TEAM_HOST` accordingly.

## Notes on Docling
- Docling is included in `requirements.txt`. If image build is slow or large, you can comment it out; Markdown/TXT docs will still be ingested.
- For PDFs/DOCX, Docling improves parsing quality.

## Project Structure
```
app/
  main.py           # FastAPI app + endpoints
  rag.py            # Qdrant + FastEmbed RAG pipeline
  litemaas_client.py# LiteMAAS OpenAI-compatible client (mockable)
  static/           # Frontend UI (HTML/CSS/JS)
Dockerfile
podman-compose.yml
requirements.txt
tests/test_smoke.py
```

## Security and Best Practices
- No secrets committed; use env vars
- Minimal exposed ports; CORS open for simplicity in hackathon
- Input validated on server
- Clear provenance—sources are returned with each answer

## Helper Scripts

### Test MaaS Connection
```bash
make test-maas
# Validates configuration and tests Granite API
```

### Command-Line Query Tool
```bash
python3 granite_cli.py "What is open source?"
python3 granite_cli.py "Explain containers" --max-tokens 200 --verbose
```

Useful for testing prompts and debugging without running the full app.

## Makefile Targets

Run `make help` to see all available commands:
- `make setup-env` - Create .env from template
- `make test-maas` - Test MaaS connection
- `make build` - Build container image
- `make run` - Run with podman-compose
- `make push` - Push to registry
- `make test` - Run pytest tests
- `make logs` - Show application logs
- `make stop` - Stop containers
- `make clean` - Stop and remove containers + volumes

## Troubleshooting
- If `/health` shows `collection_exists=false`, ensure Qdrant is up
- If ingestion fails due to Docling, comment it in `requirements.txt` or use Markdown/TXT
- Use mock mode locally: `export LITEMAAS_MOCK=1`
- Run `make test-maas` to diagnose MaaS connection issues
- Check logs with `make logs`

Enjoy building and learning!


