# Granite MaaS Demo App - Cheat Sheet

Quick reference for common tasks.

## First-Time Setup

```bash
# 1. Create environment file
make setup-env

# 2. Edit .env with your API key
nano .env  # or vi, code, etc.

# Required variables:
#   LITEMAAS_API_KEY=your_key_here
#   LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443

# 3. Test connection
make test-maas

# 4. Run application
make run
```

## Common Commands

```bash
# Start application
make run

# View logs
make logs

# Stop application
make stop

# Restart application
make stop && make run

# Remove everything (including volumes)
make clean

# Run tests
make test

# See all available commands
make help
```

## Quick URLs

```
Web UI:      http://localhost:18089
Health:      http://localhost:18089/health
API Docs:    http://localhost:18089/docs
Qdrant UI:   http://localhost:6333/dashboard
```

## Testing MaaS

```bash
# Test connection
make test-maas

# Query from command line
python3 granite_cli.py "What is open source?"

# With options
python3 granite_cli.py "Explain containers" \
  --max-tokens 200 \
  --temperature 0.7 \
  --verbose

# Get JSON output
python3 granite_cli.py "Hello" --json
```

## API Examples

### Chat Request
```bash
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What is Red Hat?"}'
```

### Health Check
```bash
curl http://localhost:18089/health
```

### Manual Ingestion
```bash
curl -X POST http://localhost:18089/api/ingest
```

## Environment Variables Reference

### Required
```bash
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_API_KEY=your_api_key_here
```

### Optional (with defaults)
```bash
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_TEMPERATURE=0.3
LITEMAAS_MAX_TOKENS=512
LITEMAAS_USE_CHAT=0
LITEMAAS_MOCK=0
```

### Qdrant Settings
```bash
QDRANT_HOST=qdrant
QDRANT_PORT=6333
QDRANT_COLLECTION=mentor_docs
```

## Troubleshooting

### Check if containers are running
```bash
podman ps
```

### View logs
```bash
make logs
# or
podman-compose logs -f app
podman-compose logs -f qdrant
```

### Test MaaS directly
```bash
curl -X POST "$LITEMAAS_BASE_URL/v1/completions" \
  -H "Authorization: Bearer $LITEMAAS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "granite-3-3-8b-instruct",
    "prompt": "Hello!",
    "max_tokens": 20,
    "temperature": 0
  }'
```

### Reset everything
```bash
make clean
make run
```

### Run in mock mode (no MaaS calls)
```bash
# Edit .env
LITEMAAS_MOCK=1

# Restart
make stop && make run
```

## Development

### Run locally without containers
```bash
# Install dependencies
pip install -r requirements.txt

# Run with mock mode
export LITEMAAS_MOCK=1
export DISABLE_QDRANT=1
uvicorn app.main:app --reload --port 8080
```

### Run tests
```bash
pytest -q
# or
pytest -v
# or
pytest tests/test_smoke.py -v
```

## Container Management

### Build image
```bash
podman build -t mentor-bot:latest .
```

### Push to registry
```bash
export REGISTRY=registry.192.168.1.117.sslip.io
make push
```

### Pull on server
```bash
podman pull registry.192.168.1.117.sslip.io/demo/mentor-bot:latest
```

## Configuration Files

```
env.template              # Template for .env
.env                      # Your configuration (gitignored)
podman-compose.yml        # Container orchestration
Makefile                  # Task automation
```

## Documentation Files

```
README.md                        # Project overview
QUICKSTART_GRANITE.md            # Step-by-step setup
GRANITE_MAAS_INTEGRATION.md      # Technical architecture
CHANGES_SUMMARY.md               # What changed
CHEATSHEET.md                    # This file
docs/litemaas_reference.md       # API reference
```

## Helper Scripts

```
test_maas_connection.py    # Test MaaS connectivity
granite_cli.py             # Command-line query tool
```

## Error Messages

### "401 Unauthorized"
- Check `LITEMAAS_API_KEY` in .env
- Run `make test-maas` to verify

### "404 Not Found"
- Verify `LITEMAAS_BASE_URL` is correct
- Check endpoint path (completions vs chat)

### "collection_exists: false"
- Wait for auto-ingestion (30 seconds)
- Or run: `curl -X POST http://localhost:18089/api/ingest`

### "Connection timeout"
- Check network connectivity
- Reduce `LITEMAAS_MAX_TOKENS`
- Verify firewall settings

## Production Deployment

```bash
# On server with .env configured
export LITEMAAS_BASE_URL=https://...
export LITEMAAS_API_KEY=your_key
export TEAM_HOST=teamX.192.168.1.117.sslip.io

podman-compose pull
podman-compose up -d
```

## Quick Reference: Response Times

- Health check: ~10ms
- Vector search: 50-200ms
- LLM inference: 2-15 seconds
- Total request: ~2-15 seconds

## Useful Logs to Check

```bash
# Application startup
make logs | grep startup

# MaaS requests
make logs | grep "LiteMAAS"

# Ingestion
make logs | grep "ingest"

# Errors
make logs | grep -i error
```

## Getting Help

1. Check `make logs`
2. Run `make test-maas`
3. Verify `curl http://localhost:18089/health`
4. Review `QUICKSTART_GRANITE.md`
5. Check `docs/litemaas_reference.md`
6. Review `GRANITE_MAAS_INTEGRATION.md` for architecture

---

**Pro Tips:**
- Always run `make test-maas` after changing .env
- Use `--verbose` flag on CLI tools for debugging
- Check health endpoint before debugging
- Mock mode is great for offline testing
- Logs are your friend: `make logs`

