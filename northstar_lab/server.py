"""Standard-library HTTP boundary for the Northstar Relay lab."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from .core import ServiceConfig, health, process_reminder, readiness


class NorthstarHandler(BaseHTTPRequestHandler):
    config = ServiceConfig()

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/health":
            self._send(200, health(self.config))
            return
        if path == "/ready":
            status, body = readiness(self.config)
            self._send(status, body)
            return
        self._send(404, {"status": "not_found", "path": path})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/reminders":
            self._send(404, {"status": "not_found", "path": path})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(size) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._send(400, {"status": "rejected", "reason": "invalid_json"})
            return
        result = process_reminder(
            payload,
            self.config,
            request_id=self.headers.get("X-Request-ID", "request-http-001"),
        )
        self._send(int(result["http_status"]), result)


def make_server(host: str, port: int, config: ServiceConfig) -> ThreadingHTTPServer:
    handler = type("ConfiguredNorthstarHandler", (NorthstarHandler,), {"config": config})
    return ThreadingHTTPServer((host, port), handler)
