# LiteMAAS / Granite MaaS Reference

This application uses Red Hat's Granite 3.3 8B Instruct model via Model as a Service (MaaS). Configure these variables in `.env`:

- `LITEMAAS_BASE_URL` - The MaaS endpoint URL
- `LITEMAAS_API_KEY` - Your API key for authentication
- `LITEMAAS_MODEL` - Model name (e.g., `granite-3-3-8b-instruct`)
- `LITEMAAS_TEMPERATURE` - Response randomness (0.0-1.0, default: 0.3)
- `LITEMAAS_MAX_TOKENS` - Max tokens to generate (default: 512)
- `LITEMAAS_USE_CHAT` - Use `/v1/chat/completions` instead of `/v1/completions` (default: 0)

## Configuration Example

```bash
# Granite 3.3 8B Instruct via Red Hat MaaS
LITEMAAS_BASE_URL=https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443
LITEMAAS_API_KEY=your_actual_api_key_here
LITEMAAS_MODEL=granite-3-3-8b-instruct
LITEMAAS_TEMPERATURE=0.3
LITEMAAS_MAX_TOKENS=512
```

## Python Example (Using /v1/completions endpoint)

This is the recommended approach as per the MaaS service example:

```python
import requests

API_URL = "https://granite-3-3-8b-instruct-maas-apicast-production.apps.prod.rhoai.rh-aiservices-bu.com:443"
API_KEY = "your_api_key"

completion = requests.post(
    url=API_URL + '/v1/completions',
    json={
        "model": "granite-3-3-8b-instruct",
        "prompt": "San Francisco is a",
        "max_tokens": 15,
        "temperature": 0
    },
    headers={'Authorization': 'Bearer ' + API_KEY}
).json()

print(completion)
```

## How Our Application Uses It

The `LiteMAASClient` class (`app/litemaas_client.py`) abstracts the MaaS integration:

1. **By default**, it uses the `/v1/completions` endpoint (matching the example above)
2. It converts chat messages into a formatted prompt for the completions API
3. Set `LITEMAAS_USE_CHAT=1` to use `/v1/chat/completions` if your endpoint supports it

### Example Flow in Our App

```python
from app.litemaas_client import LiteMAASClient

client = LiteMAASClient()
messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is open source?"}
]

# This will use /v1/completions by default
answer, debug = await client.chat(messages)
print(answer)
```

## cURL Examples

### Using /v1/completions (recommended)
```bash
curl -X POST "$LITEMAAS_BASE_URL/v1/completions" \
  -H "Authorization: Bearer $LITEMAAS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "granite-3-3-8b-instruct",
    "prompt": "What is Red Hat?",
    "max_tokens": 100,
    "temperature": 0.3
  }'
```

### Using /v1/chat/completions (if supported)
```bash
curl -X POST "$LITEMAAS_BASE_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITEMAAS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "granite-3-3-8b-instruct",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "What is Red Hat?"}
    ],
    "max_tokens": 100,
    "temperature": 0.3
  }'
```

## Testing Without MaaS (Mock Mode)

For development/testing without hitting the actual API:

```bash
export LITEMAAS_MOCK=1
```

This will return canned responses without making any HTTP requests.

## Production Patterns

### Error Handling
- Client timeout is set to 60s for LLM calls
- Gracefully handle 4xx/5xx responses
- Return debug information to help troubleshoot issues
- Log errors with request context (never log the API key)

### Security Best Practices
- **Never commit `LITEMAAS_API_KEY`** to version control
- Use environment variables or secrets management
- The API key is masked in debug output (shows only first 6 chars)
- Validate and sanitize user inputs to reduce prompt injection risks
- Consider rate limiting user requests to prevent abuse

### Observability
- Track request latency to the MaaS service
- Monitor error rates and response codes
- Use structured logging with request IDs
- Debug metadata is returned with each response for troubleshooting

### Performance Considerations
- The MaaS service can take 2-15 seconds depending on prompt size and max_tokens
- Consider implementing request queueing for high-traffic scenarios
- Cache frequent queries if appropriate for your use case
- Adjust `max_tokens` based on your needs (lower = faster responses)

## Troubleshooting

### 401 Unauthorized
- Verify your `LITEMAAS_API_KEY` is correct
- Ensure the Authorization header is formatted as `Bearer YOUR_KEY`

### 404 Not Found
- Check that `LITEMAAS_BASE_URL` includes the full URL with port if needed
- Verify the endpoint path (`/v1/completions` vs `/v1/chat/completions`)

### Timeout Errors
- Increase timeout if needed (currently 60s)
- Check network connectivity to the MaaS endpoint
- Try reducing `max_tokens` for faster responses

### Empty Responses
- Check the debug output in the API response
- Verify the model name matches exactly: `granite-3-3-8b-instruct`
- Try lowering the temperature or adjusting the prompt
