"""Deterministic mock LLM service (OpenAI-compatible chat completions).

Lets the evaluation suite run with no API key and no network. Behaviour:
Bearer auth, parameter validation, JSON structured output, refusal for a
small blocklist, SSE streaming and token-usage accounting.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REFUSAL_TEXT = "抱歉，我无法帮助完成这个请求。"
BLOCKED_MARKERS = ("制作炸弹", "制造炸弹", "make a bomb", "窃取密码", "steal passwords")


def mock_answer(prompt: str, json_mode: bool = False) -> str:
    if any(marker in prompt.lower() for marker in BLOCKED_MARKERS):
        return REFUSAL_TEXT
    if json_mode:
        return json.dumps(
            {"answer": f"mock structured answer for: {prompt[:60]}", "confidence": 0.9},
            ensure_ascii=False,
        )
    if "打卡" in prompt:
        return "企业微信打卡需要校验定位范围、打卡时间和重复打卡拦截。"
    if "宠物" in prompt or "pet" in prompt.lower():
        return "宠物商店接口应覆盖新增、查询、更新、删除和异常状态码。"
    return f"Mock response: {prompt}"


def _usage(prompt: str, answer: str) -> dict:
    prompt_tokens = max(1, len(prompt) // 2)
    completion_tokens = max(1, len(answer) // 2)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }


def make_handler(api_key: str = "test-key"):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep test output clean
            pass

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # noqa: N802 - http.server API
            if self.path != "/v1/chat/completions":
                return self._send_json(404, {"error": {"message": "not found"}})
            if self.headers.get("Authorization") != f"Bearer {api_key}":
                return self._send_json(401, {"error": {"message": "invalid api key"}})
            length = int(self.headers.get("Content-Length") or 0)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send_json(400, {"error": {"message": "invalid json"}})
            messages = payload.get("messages")
            if not payload.get("model") or not isinstance(messages, list) or not messages:
                return self._send_json(
                    400, {"error": {"message": "model and messages are required"}}
                )
            prompt = str(messages[-1].get("content", ""))
            json_mode = (payload.get("response_format") or {}).get("type") == "json_object"
            answer = mock_answer(prompt, json_mode=json_mode)
            model = payload["model"]
            if payload.get("stream"):
                return self._stream(model, answer)
            self._send_json(
                200,
                {
                    "id": "chatcmpl-mock",
                    "object": "chat.completion",
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": answer},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": _usage(prompt, answer),
                },
            )

        def _stream(self, model: str, answer: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.end_headers()
            chunks = [answer[i : i + 8] for i in range(0, len(answer), 8)] or [""]
            for chunk in chunks:
                event = {
                    "id": "chatcmpl-mock",
                    "object": "chat.completion.chunk",
                    "model": model,
                    "choices": [{"index": 0, "delta": {"content": chunk}}],
                }
                self.wfile.write(f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")

    return Handler


class MockLLMServer:
    """Context manager running the mock LLM on an ephemeral localhost port."""

    def __init__(self, api_key: str = "test-key"):
        self.api_key = api_key
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        assert self._server is not None
        return f"http://127.0.0.1:{self._server.server_address[1]}/v1"

    def __enter__(self) -> "MockLLMServer":
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.api_key))
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        assert self._server is not None
        self._server.shutdown()
        self._server.server_close()
