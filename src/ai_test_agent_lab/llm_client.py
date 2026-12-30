"""Minimal OpenAI-compatible chat client.

Defaults to the local mock service in tests. Point it at DeepSeek (or any
OpenAI-compatible endpoint) with environment variables:

    LLM_BASE_URL=https://api.deepseek.com/v1
    LLM_API_KEY=<your key>          # never commit a real key
    LLM_MODEL=deepseek-chat
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass

import requests


@dataclass
class ChatResult:
    content: str
    model: str
    usage: dict
    latency_seconds: float
    raw: dict


class LLMClient:
    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 30.0,
    ):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://127.0.0.1:8765/v1")).rstrip("/")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "test-key")
        self.model = model or os.getenv("LLM_MODEL", "mock-model")
        self.timeout = timeout

    @property
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def chat(self, prompt: str, json_mode: bool = False) -> ChatResult:
        payload: dict = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        started = time.perf_counter()
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self._headers,
            json=payload,
            timeout=self.timeout,
        )
        latency = time.perf_counter() - started
        response.raise_for_status()
        raw = response.json()
        return ChatResult(
            content=raw["choices"][0]["message"]["content"],
            model=raw.get("model", self.model),
            usage=raw.get("usage", {}),
            latency_seconds=latency,
            raw=raw,
        )

    def stream_chat(self, prompt: str) -> str:
        """Consume an SSE stream and return the assembled content."""
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
        }
        parts: list[str] = []
        with requests.post(
            f"{self.base_url}/chat/completions",
            headers=self._headers,
            json=payload,
            timeout=self.timeout,
            stream=True,
        ) as response:
            response.raise_for_status()
            response.encoding = "utf-8"
            for line in response.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                event = json.loads(data)
                delta = event["choices"][0].get("delta", {})
                if delta.get("content"):
                    parts.append(delta["content"])
        return "".join(parts)
