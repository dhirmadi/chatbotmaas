# Quick Start with Granite MaaS

This guide will help you get the Open Source Mentor Bot running with Red Hat's Granite 3.3 8B Instruct model via MaaS.

## Prerequisites

- Podman and podman-compose installed
- Access to Red Hat's Granite MaaS service
- Your MaaS API key

## Step-by-Step Setup

### 1. Clone and Navigate

```bash
cd demo-app
```

### 2. Create Environment Configuration

```bash
make setup-env
# This creates .env from env.template
```

### 3. Edit .env File

Open `.env` and configure your Granite MaaS settings:

```bash
# Required: Update these values
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_API_KEY=your_actual_api_key_here

# Optional: Adjust these if needed
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_TEMPERATURE=0.3
LITEMAAS_MAX_TOKENS=512
```

### 4. Test MaaS Connection (Optional but Recommended)

Before running the full application, verify your MaaS connection:

```bash
make test-maas
```

This will:
- Validate your configuration
- Test authentication with your API key
- Send a simple request to the Granite model
- Show you the response

Expected output:
```
✅ Success! MaaS connection working.
🤖 Generated text: Hello from Granite!
```

If this fails, fix the issues before proceeding to the next step.

### 5. Run with Podman Compose

```bash
make run
```

This will:
- Build the container image
- Start Qdrant vector database
- Start the application
- Auto-ingest documentation from `docs/`

### 6. Verify It's Running

Check the health endpoint:

```bash
curl http://localhost:18089/health
```

Expected response:
```json
{
  "ok": true,
  "details": {
    "ok": true,
    "collection_exists": true,
    "collection": "mentor_docs",
    "qdrant_host": "qdrant",
    "qdrant_port": 6333,
    "num_vectors": 15
  }
}
```

### 7. Test the Chat API

```bash
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What is open source?"}'
```

### 8. Access the Web UI

Open your browser to:

```
http://localhost:18089
```

## Helper Tools

### Testing MaaS Connection

Test your MaaS configuration before running the full application:

```bash
make test-maas
# or directly:
python3 test_maas_connection.py
```

### Command-Line Query Tool

Query Granite directly from the command line:

```bash
# Simple query
python3 granite_cli.py "What is Red Hat?"

# With options
python3 granite_cli.py "Explain open source" --max-tokens 200 --temperature 0.7

# Verbose output
python3 granite_cli.py "What are containers?" --verbose

# Get full JSON response
python3 granite_cli.py "Hello Granite" --json
```

This is useful for:
- Testing prompts before adding them to your app
- Debugging response issues
- Quick experiments with different parameters

### Viewing Logs

```bash
make logs
```

### Stopping the Application

```bash
make stop
```

## Troubleshooting

### Issue: "LLM error 401"

**Problem:** API key authentication failed

**Solution:**
1. Verify your `LITEMAAS_API_KEY` is correct in `.env`
2. Check there are no extra spaces or quotes around the key
3. Restart: `make stop && make run`

### Issue: "LLM error 404"

**Problem:** Endpoint not found

**Solution:**
1. Verify `LITEMAAS_BASE_URL` includes the full URL with port
2. Ensure the URL is: `https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443`

### Issue: "Connection timeout"

**Problem:** Can't reach the MaaS service

**Solution:**
1. Check network connectivity from your container
2. Test manually: `curl -I $LITEMAAS_BASE_URL`
3. Verify firewall/proxy settings

### Issue: "collection_exists: false"

**Problem:** Qdrant vector database not initialized

**Solution:**
1. Wait 30 seconds for initialization
2. Manually trigger ingestion:
   ```bash
   curl -X POST http://localhost:18089/api/ingest
   ```
3. Check logs: `make logs`

### Issue: Empty or generic responses

**Problem:** Model may not be receiving proper context

**Solution:**
1. Check debug output in the API response
2. Verify documents were ingested (check health endpoint)
3. Try adjusting `LITEMAAS_TEMPERATURE` (lower = more focused)

## Testing Without MaaS (Mock Mode)

If you want to test the application without hitting the actual MaaS API:

```bash
# Add to .env
LITEMAAS_MOCK=1
```

Then restart:
```bash
make stop && make run
```

Mock mode will return canned responses without making HTTP requests to the MaaS service.

## Configuration for Production

For production deployments, consider:

1. **Security:**
   - Never commit `.env` to version control (it's in `.gitignore`)
   - Use secrets management (Kubernetes secrets, HashiCorp Vault, etc.)
   - Enable TLS/HTTPS for the application

2. **Performance:**
   - Adjust `LITEMAAS_MAX_TOKENS` based on your needs (lower = faster)
   - Consider caching frequent queries
   - Monitor response times and adjust `LITEMAAS_TEMPERATURE`

3. **Reliability:**
   - Set up health monitoring
   - Implement request queueing for high traffic
   - Configure appropriate resource limits in podman-compose.yml

## Advanced: Custom Prompts

The system prompt is defined in `app/main.py`. To customize the bot's behavior:

```python
system_prompt = (
    "You are the Open Source Mentor Bot. You answer beginner questions about open source "
    "and Red Hat-style collaboration, using the provided context from the team's docs. "
    "Be concise, friendly, and actionable. When relevant, cite the specific source filenames."
)
```

Edit this to change how the bot responds to questions.

## Advanced: Using Chat Endpoint

By default, the application uses the `/v1/completions` endpoint (as per the MaaS example). If your MaaS instance supports OpenAI's chat completions format, you can switch:

```bash
# Add to .env
LITEMAAS_USE_CHAT=1
```

This will use `/v1/chat/completions` instead.

## Resources

- Full documentation: `docs/litemaas_reference.md`
- Architecture overview: `docs/architecture_overview.md`
- Podman cheatsheet: `docs/cheatsheet_podman.md`

## Support

For issues or questions:
1. Check the logs: `make logs`
2. Verify health: `curl http://localhost:18089/health`
3. Review the debug output in API responses
4. Consult `docs/litemaas_reference.md` for detailed troubleshooting

Happy mentoring! 🎓

