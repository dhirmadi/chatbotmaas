#!/usr/bin/env python3
"""
Test script to verify Granite MaaS connection and configuration.

Usage:
    python test_maas_connection.py

Requirements:
    - .env file with LITEMAAS_BASE_URL and LITEMAAS_API_KEY configured
    - requests library installed
"""

import os
import sys
import json
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ Error: 'requests' library not installed")
    print("   Install it with: pip install requests")
    sys.exit(1)

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ Loaded .env from {env_path}")
    else:
        print("⚠️  No .env file found")
except ImportError:
    print("⚠️  python-dotenv not installed, relying on environment variables")


def mask_key(key: str, show: int = 6) -> str:
    """Mask API key for safe display."""
    if not key:
        return "(not set)"
    if len(key) <= show:
        return "***"
    return f"{key[:show]}***"


def test_maas_connection():
    """Test connection to LiteLLM MaaS service."""
    
    print("\n" + "="*70)
    print("LiteLLM MaaS Connection Test")
    print("="*70 + "\n")
    
    # Check configuration
    base_url = os.getenv("LITEMAAS_BASE_URL", "")
    api_key = os.getenv("LITEMAAS_API_KEY", "")
    model = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B-16E-W4A16")
    use_chat = os.getenv("LITEMAAS_USE_CHAT", "1") == "1"
    
    print("Configuration:")
    print(f"  LITEMAAS_BASE_URL: {base_url or '(not set)'}")
    print(f"  LITEMAAS_API_KEY:  {mask_key(api_key)}")
    print(f"  LITEMAAS_MODEL:    {model}")
    print(f"  LITEMAAS_USE_CHAT: {use_chat}")
    print()
    
    # Validate configuration
    if not base_url:
        print("❌ Error: LITEMAAS_BASE_URL not set")
        print("   Set it in .env or environment")
        return False
    
    if not api_key:
        print("❌ Error: LITEMAAS_API_KEY not set")
        print("   Set it in .env or environment")
        return False
    
    # Prepare request
    endpoint = "/v1/chat/completions" if use_chat else "/v1/completions"
    url = base_url.rstrip("/") + endpoint
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    if use_chat:
        # Chat completions format
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": "Say 'Hello from Granite!' in one sentence."}
            ],
            "max_tokens": 20,
            "temperature": 0
        }
    else:
        # Completions format (default, as per MaaS example)
        payload = {
            "model": model,
            "prompt": "Say 'Hello from Granite!' in one sentence.",
            "max_tokens": 20,
            "temperature": 0
        }
    
    print(f"Testing connection to: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\nSending request...")
    
    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Success! MaaS connection working.")
            print("\nResponse:")
            print(json.dumps(data, indent=2))
            
            # Extract and display the generated text
            try:
                if use_chat:
                    text = data["choices"][0]["message"]["content"]
                else:
                    # Try both possible response formats
                    text = data["choices"][0].get("text") or data["choices"][0]["message"]["content"]
                
                print(f"\n🤖 Generated text: {text}")
            except Exception as e:
                print(f"\n⚠️  Could not extract text: {e}")
            
            return True
            
        elif response.status_code == 401:
            print("\n❌ Authentication failed (401 Unauthorized)")
            print("   Check your LITEMAAS_API_KEY is correct")
            print(f"   Response: {response.text}")
            return False
            
        elif response.status_code == 404:
            print("\n❌ Endpoint not found (404)")
            print(f"   Verify the URL and endpoint: {url}")
            print(f"   Response: {response.text}")
            return False
            
        else:
            print(f"\n❌ Error: HTTP {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out")
        print("   The MaaS service may be slow or unreachable")
        return False
        
    except requests.exceptions.ConnectionError as e:
        print("\n❌ Connection error")
        print(f"   Cannot reach {base_url}")
        print(f"   Error: {e}")
        return False
        
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False


def main():
    """Main entry point."""
    success = test_maas_connection()
    
    print("\n" + "="*70)
    if success:
        print("✅ All tests passed! Your MaaS configuration is working.")
        print("\nYou can now run the application:")
        print("  make run")
    else:
        print("❌ Tests failed. Please fix the issues above.")
        print("\nTroubleshooting:")
        print("  1. Check your .env file has correct values")
        print("  2. Verify LITEMAAS_API_KEY is valid")
        print("  3. Ensure LITEMAAS_BASE_URL is correct")
        print("  4. See docs/litemaas_reference.md for help")
    print("="*70 + "\n")
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

