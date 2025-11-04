#!/usr/bin/env python3
"""
Simple CLI to interact with LiteLLM MaaS directly.

Usage:
    python granite_cli.py "Your question here"
    python granite_cli.py "What is open source?" --max-tokens 100
    
Environment variables (from .env):
    LITEMAAS_BASE_URL
    LITEMAAS_API_KEY
    LITEMAAS_MODEL
    LITEMAAS_TEMPERATURE
    LITEMAAS_MAX_TOKENS
"""

import os
import sys
import json
import argparse
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ Error: 'requests' library not installed")
    print("   Install it with: pip install requests")
    sys.exit(1)

# Try to load .env file
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass


def query_granite(
    prompt: str,
    max_tokens: int = None,
    temperature: float = None,
    verbose: bool = False
) -> dict:
    """Query the LiteLLM MaaS service."""
    
    base_url = os.getenv("LITEMAAS_BASE_URL", "")
    api_key = os.getenv("LITEMAAS_API_KEY", "")
    model = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B-16E-W4A16")
    
    if max_tokens is None:
        max_tokens = int(os.getenv("LITEMAAS_MAX_TOKENS", "512"))
    
    if temperature is None:
        temperature = float(os.getenv("LITEMAAS_TEMPERATURE", "0.3"))
    
    use_chat = os.getenv("LITEMAAS_USE_CHAT", "1") == "1"
    
    if not base_url or not api_key:
        raise ValueError("LITEMAAS_BASE_URL and LITEMAAS_API_KEY must be set")
    
    endpoint = "/v1/chat/completions" if use_chat else "/v1/completions"
    url = base_url.rstrip("/") + endpoint
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    if use_chat:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
    else:
        payload = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
    
    if verbose:
        print(f"📡 Endpoint: {url}", file=sys.stderr)
        print(f"🤖 Model: {model}", file=sys.stderr)
        print(f"🎚️  Temperature: {temperature}", file=sys.stderr)
        print(f"📏 Max tokens: {max_tokens}", file=sys.stderr)
        print(file=sys.stderr)
    
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    
    if response.status_code != 200:
        raise RuntimeError(
            f"Error {response.status_code}: {response.text}"
        )
    
    data = response.json()
    
    # Extract text
    if use_chat:
        text = data["choices"][0]["message"]["content"]
    else:
        text = data["choices"][0].get("text") or data["choices"][0]["message"]["content"]
    
    return {
        "text": text.strip(),
        "raw_response": data if verbose else None
    }


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Query LiteLLM MaaS from the command line",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "What is Red Hat?"
  %(prog)s "Explain open source" --max-tokens 200
  %(prog)s "List 3 benefits of containers" --temperature 0.7 --verbose
  
Environment:
  Reads configuration from .env file or environment variables:
  - LITEMAAS_BASE_URL (required)
  - LITEMAAS_API_KEY (required)
  - LITEMAAS_MODEL (default: Llama-4-Scout-17B-16E-W4A16)
  - LITEMAAS_TEMPERATURE (default: 0.3)
  - LITEMAAS_MAX_TOKENS (default: 512)
        """
    )
    
    parser.add_argument(
        "prompt",
        help="The prompt/question to send to Granite"
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        help="Maximum tokens to generate (default: from env or 512)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        help="Sampling temperature 0.0-1.0 (default: from env or 0.3)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed request information"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output full JSON response"
    )
    
    args = parser.parse_args()
    
    try:
        result = query_granite(
            prompt=args.prompt,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            verbose=args.verbose
        )
        
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(result["text"])
        
        return 0
        
    except ValueError as e:
        print(f"❌ Configuration error: {e}", file=sys.stderr)
        print("\nMake sure .env file exists with LITEMAAS_BASE_URL and LITEMAAS_API_KEY", file=sys.stderr)
        return 1
        
    except RuntimeError as e:
        print(f"❌ API error: {e}", file=sys.stderr)
        return 1
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

