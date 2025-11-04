import os
import json
from typing import Any, Dict, List, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def _mask(s: str, keep: int = 6) -> str:
    if not s:
        return s
    return s[:keep] + "***" if len(s) > keep else "***"


class LiteMAASClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("LITEMAAS_BASE_URL", "http://localhost:8000")
        self.api_key = os.getenv("LITEMAAS_API_KEY", "")
        self.model = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B-16E-W4A16")
        self.mock = os.getenv("LITEMAAS_MOCK", "0") == "1"
        self.use_chat = os.getenv("LITEMAAS_USE_CHAT", "1") == "1"  # default to chat for LiteLLM provider

        # HTTP session with basic retries
        self.session = requests.Session()
        retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def _build_prompt(self, messages: List[Dict[str, str]]) -> str:
        parts: List[str] = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                parts.append(f"System: {content}\n")
            elif role == "assistant":
                parts.append(f"Assistant: {content}\n")
            else:
                parts.append(f"User: {content}\n")
        parts.append("Assistant:")
        return "\n".join(parts)

    async def chat(self, messages: List[Dict[str, str]]) -> Tuple[str, Dict[str, Any]]:
        if self.mock:
            answer = (
                "Here's a helpful answer based on your docs. Remember to embrace open collaboration, "
                "automation, and transparency. If you'd like, I can point you to specific files in the docs!"
            )
            return answer, {
                "mode": "mock",
                "request": {
                    "endpoint": "/v1/completions",
                    "model": self.model,
                },
            }

        temperature = float(os.getenv("LITEMAAS_TEMPERATURE", "0.3"))
        max_tokens = int(os.getenv("LITEMAAS_MAX_TOKENS", "512"))

        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        if not self.use_chat:
            # Prefer /v1/completions per provided example
            url = self.base_url.rstrip("/") + "/v1/completions"
            prompt = self._build_prompt(messages)
            body = {
                "model": self.model,
                "prompt": prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            resp = self.session.post(url, headers=headers, json=body, timeout=60)
            if resp.status_code >= 300:
                raise RuntimeError(f"LiteMAAS error {resp.status_code}: {resp.text}")
            data = resp.json()
            try:
                text = data["choices"][0].get("text") or data["choices"][0]["message"]["content"]
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(f"Unexpected response: {data}") from exc
            debug = {
                "mode": "completions",
                "request": {
                    "endpoint": "/v1/completions",
                    "model": self.model,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "prompt_chars": len(prompt),
                    "auth": _mask(self.api_key),
                    "base_url": self.base_url,
                    "auth_present": bool(self.api_key),
                },
                "response_keys": list(data.keys()) if isinstance(data, dict) else str(type(data)),
            }
            return (text or "").strip(), debug

        # Chat fallback if requested
        url = self.base_url.rstrip("/") + "/v1/chat/completions"
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        resp = self.session.post(url, headers=headers, json=body, timeout=60)
        if resp.status_code >= 300:
            raise RuntimeError(f"LiteMAAS error {resp.status_code}: {resp.text}")
        data = resp.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Unexpected response: {data}") from exc
        debug = {
            "mode": "chat",
            "request": {
                "endpoint": "/v1/chat/completions",
                "model": self.model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "auth": _mask(self.api_key),
                "base_url": self.base_url,
                "auth_present": bool(self.api_key),
            },
            "response_keys": list(data.keys()) if isinstance(data, dict) else str(type(data)),
        }
        return (text or "").strip(), debug


