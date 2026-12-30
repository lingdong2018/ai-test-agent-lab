"""Local mock Petstore service + retry/log-analysis helpers.

Mirrors the classic Swagger Petstore shape used in API-testing practice:
CRUD, api_key auth on writes, documented error codes, one flaky endpoint
for retry verification, and a request log that can be summarised into a
small analysis report.
"""

from __future__ import annotations

import json
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import requests


class PetstoreState:
    def __init__(self):
        self.pets: dict[int, dict] = {
            1: {"id": 1, "name": "doggie", "status": "available"},
            2: {"id": 2, "name": "kitty", "status": "pending"},
        }
        self.next_id = 3
        self.flaky_hits = 0
        self.request_log: list[dict] = []


def make_handler(state: PetstoreState, api_key: str = "test-api-key"):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, status: int, payload) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            state.request_log.append(
                {"method": self.command, "path": self.path, "status": status}
            )
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return {}

        def _authorized(self) -> bool:
            return self.headers.get("api_key") == api_key

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/pet/findByStatus":
                status = (parse_qs(parsed.query).get("status") or ["available"])[0]
                return self._send(
                    200, [p for p in state.pets.values() if p["status"] == status]
                )
            if parsed.path == "/pet/flaky":
                state.flaky_hits += 1
                if state.flaky_hits == 1:
                    return self._send(503, {"message": "temporarily unavailable"})
                return self._send(200, {"message": "recovered", "hits": state.flaky_hits})
            pet_id = self._pet_id(parsed.path)
            if pet_id is not None:
                pet = state.pets.get(pet_id)
                if pet is None:
                    return self._send(404, {"message": "pet not found"})
                return self._send(200, pet)
            return self._send(404, {"message": "not found"})

        def do_POST(self):  # noqa: N802
            if urlparse(self.path).path != "/pet":
                return self._send(404, {"message": "not found"})
            if not self._authorized():
                return self._send(401, {"message": "missing or invalid api_key"})
            payload = self._body()
            if not payload.get("name"):
                return self._send(400, {"message": "name is required"})
            pet = {
                "id": state.next_id,
                "name": payload["name"],
                "status": payload.get("status", "available"),
            }
            state.pets[pet["id"]] = pet
            state.next_id += 1
            return self._send(201, pet)

        def do_PUT(self):  # noqa: N802
            if urlparse(self.path).path != "/pet":
                return self._send(404, {"message": "not found"})
            if not self._authorized():
                return self._send(401, {"message": "missing or invalid api_key"})
            payload = self._body()
            pet = state.pets.get(payload.get("id"))
            if pet is None:
                return self._send(404, {"message": "pet not found"})
            pet.update({k: payload[k] for k in ("name", "status") if k in payload})
            return self._send(200, pet)

        def do_DELETE(self):  # noqa: N802
            pet_id = self._pet_id(urlparse(self.path).path)
            if pet_id is None:
                return self._send(404, {"message": "not found"})
            if not self._authorized():
                return self._send(401, {"message": "missing or invalid api_key"})
            if state.pets.pop(pet_id, None) is None:
                return self._send(404, {"message": "pet not found"})
            return self._send(200, {"message": "deleted"})

        @staticmethod
        def _pet_id(path: str) -> int | None:
            parts = path.strip("/").split("/")
            if len(parts) == 2 and parts[0] == "pet" and parts[1].isdigit():
                return int(parts[1])
            return None

    return Handler


class PetstoreServer:
    def __init__(self, api_key: str = "test-api-key"):
        self.api_key = api_key
        self.state = PetstoreState()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        assert self._server is not None
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def __enter__(self) -> "PetstoreServer":
        self._server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.state, self.api_key)
        )
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        assert self._server is not None
        self._server.shutdown()
        self._server.server_close()


def request_with_retry(method: str, url: str, retries: int = 2, **kwargs) -> requests.Response:
    """Retry only transient 502/503/504 responses and connection errors."""
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = requests.request(method, url, timeout=10, **kwargs)
        except requests.ConnectionError as error:  # transient network failure
            last_error = error
            time.sleep(0.05 * (attempt + 1))
            continue
        if response.status_code in {502, 503, 504} and attempt < retries:
            time.sleep(0.05 * (attempt + 1))
            continue
        return response
    raise RuntimeError(f"request failed after {retries + 1} attempts") from last_error


def analyze_request_log(log: list[dict]) -> dict:
    """Summarise a request log into status counts and error hotspots."""
    statuses = Counter(entry["status"] for entry in log)
    errors = [entry for entry in log if entry["status"] >= 400]
    return {
        "total_requests": len(log),
        "status_counts": dict(sorted(statuses.items())),
        "error_count": len(errors),
        "error_rate": round(len(errors) / len(log), 4) if log else 0.0,
        "error_paths": dict(Counter(entry["path"] for entry in errors)),
    }


def render_log_report(analysis: dict) -> str:
    lines = [
        "# API request log analysis",
        "",
        f"- Total requests: {analysis['total_requests']}",
        f"- Errors: {analysis['error_count']} (rate {analysis['error_rate']:.2%})",
        f"- Status counts: {analysis['status_counts']}",
        f"- Error paths: {analysis['error_paths'] or 'none'}",
    ]
    return "\n".join(lines) + "\n"
