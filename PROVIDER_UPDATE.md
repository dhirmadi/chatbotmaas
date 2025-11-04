# MaaS Provider Update - November 3, 2025

## Summary

The application has been updated to use a new LiteLLM-based MaaS provider instead of the previous Granite-specific endpoint.

---

## What Changed

### Provider Details

**Previous Provider:**
- Endpoint: `https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443`
- Model: `granite-3-3-8b-instruct`
- API: `/v1/completions`
- Auth: Bearer token

**New Provider (Current):**
- Endpoint: `https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com`
- Model: `Llama-4-Scout-17B-16E-W4A16`
- API: `/v1/chat/completions`
- Auth: Bearer token with `sk-` prefix

### Configuration Changes

```bash
# OLD Configuration
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_USE_CHAT=0

# NEW Configuration
LITEMAAS_BASE_URL=https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com
LITEMAAS_API_KEY=sk-H0aO_DB7uoLryQkGhCdUfQ
LITEMAAS_MODEL=Llama-4-Scout-17B-16E-W4A16
LITEMAAS_USE_CHAT=1
```

---

## Files Updated

### 1. `app/litemaas_client.py`
**Changed defaults to match new provider:**
```python
# Before
self.model = os.getenv("LITEMAAS_MODEL", "granite-3-3-8b-instruct")
self.use_chat = os.getenv("LITEMAAS_USE_CHAT", "0") == "1"

# After
self.model = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B-16E-W4A16")
self.use_chat = os.getenv("LITEMAAS_USE_CHAT", "1") == "1"
```

### 2. `env.template`
**Updated with both provider options:**
- Current production: LiteLLM (uncommented)
- Alternative: Granite (commented out)
- Clear documentation of which settings apply to which provider

### 3. `test_maas_connection.py`
**Updated defaults and labels:**
- Changed "Granite MaaS" → "LiteLLM MaaS"
- Updated default model name
- Updated default use_chat setting

### 4. `granite_cli.py`
**Updated defaults and documentation:**
- Changed references from "Granite MaaS" → "LiteLLM MaaS"
- Updated default model name
- Updated default use_chat setting

### 5. `docs/review.md`
**Updated code review to reflect new provider:**
- Documented both providers
- Updated recommendations
- Clarified configuration approach

---

## Migration Steps

### For Existing Deployments

If you have an existing deployment, update your `.env` file or environment variables:

```bash
# 1. Update the base URL
LITEMAAS_BASE_URL=https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com

# 2. Update the API key (from server/secrets manager)
LITEMAAS_API_KEY=sk-H0aO_DB7uoLryQkGhCdUfQ

# 3. Update the model
LITEMAAS_MODEL=Llama-4-Scout-17B-16E-W4A16

# 4. Enable chat completions endpoint
LITEMAAS_USE_CHAT=1
```

### For New Deployments

```bash
# 1. Copy template
make setup-env

# 2. Edit .env
# The template now has correct defaults for LiteLLM provider

# 3. Add your API key
# Replace 'your_api_key_here' with actual key

# 4. Test connection
make test-maas

# 5. Deploy
make run
```

---

## Testing the New Provider

### 1. Test with CLI Tool

```bash
python3 granite_cli.py "Hello, world!" --verbose
```

Expected output:
```
📡 Endpoint: https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com/v1/chat/completions
🤖 Model: Llama-4-Scout-17B-16E-W4A16
...
Hello! How can I assist you today?
```

### 2. Test with Connection Script

```bash
make test-maas
```

Expected output:
```
✅ Success! MaaS connection working.
🤖 Generated text: Hello! ...
```

### 3. Test Full Application

```bash
# Start application
make run

# Test API
curl -X POST http://localhost:18089/api/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What is open source?"}'
```

---

## Example API Call

The new provider uses the OpenAI-compatible chat completions format:

```bash
curl -X POST https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com/v1/chat/completions \
  -H "Authorization: Bearer sk-H0aO_DB7uoLryQkGhCdUfQ" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Llama-4-Scout-17B-16E-W4A16",
    "messages": [
      {"role": "user", "content": "Hello, world!"}
    ]
  }'
```

---

## Backward Compatibility

### Switching Back to Granite Provider

If you need to switch back to the Granite provider, update your `.env`:

```bash
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_USE_CHAT=0
```

The application supports both providers through environment variable configuration.

### Multi-Provider Support

The application can work with any OpenAI-compatible API that supports either:
- `/v1/completions` endpoint (set `LITEMAAS_USE_CHAT=0`)
- `/v1/chat/completions` endpoint (set `LITEMAAS_USE_CHAT=1`)

---

## Impact Assessment

### What Improved
✅ Newer Llama 4 Scout model (17B parameters)  
✅ LiteLLM proxy provides better reliability  
✅ Standard OpenAI-compatible interface  
✅ Potentially better performance  

### What Stayed the Same
✅ Application code unchanged (config-driven)  
✅ API endpoints unchanged  
✅ UI/UX unchanged  
✅ RAG pipeline unchanged  
✅ All features work identically  

### What to Watch
⚠️ API key format changed (now has `sk-` prefix)  
⚠️ Different rate limits may apply  
⚠️ Response format slightly different (but handled by code)  
⚠️ Monitor costs (different pricing model)  

---

## Troubleshooting

### "401 Unauthorized"

**Cause:** Wrong or missing API key

**Solution:**
```bash
# Verify API key is correct
echo $LITEMAAS_API_KEY

# Should start with 'sk-'
# If not, update to the new key format
```

### "404 Not Found"

**Cause:** Wrong endpoint or `USE_CHAT` setting

**Solution:**
```bash
# Verify settings
echo $LITEMAAS_USE_CHAT  # Should be "1"
echo $LITEMAAS_BASE_URL  # Should be litellm URL

# Update if needed
export LITEMAAS_USE_CHAT=1
```

### "Model not found"

**Cause:** Wrong model name

**Solution:**
```bash
# Verify model
echo $LITEMAAS_MODEL  # Should be "Llama-4-Scout-17B-16E-W4A16"

# Update if needed
export LITEMAAS_MODEL=Llama-4-Scout-17B-16E-W4A16
```

### Empty or Generic Responses

**Cause:** Model requires different prompt structure

**Solution:**
- Check debug output in API response
- Try adjusting temperature
- Verify context is being retrieved properly

---

## Rollback Plan

If issues arise with the new provider:

```bash
# 1. Update environment variables to Granite provider
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_USE_CHAT=0
LITEMAAS_API_KEY=<granite_api_key>

# 2. Restart application
make stop && make run

# 3. Verify with test
make test-maas
```

---

## Questions?

- **Technical details:** See `docs/review.md`
- **Setup help:** See `QUICKSTART_GRANITE.md`
- **Quick reference:** See `CHEATSHEET.md`
- **API documentation:** See `docs/litemaas_reference.md`

---

**Updated:** November 3, 2025  
**Status:** ✅ Complete  
**Provider:** LiteLLM MaaS (Llama 4 Scout 17B)

