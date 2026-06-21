"""Minimal microservice using only the Python standard library.

No third-party dependencies, so it runs on a stock python image with no
pip install / PyPI access required (ideal for locked-down clusters).
"""
import json
import os
import platform
import socket
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

START_TIME = datetime.now(timezone.utc)
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, {"status": "ok"})
            return
        self._send(
            200,
            {
                "service": "int-tks-demo",
                "message": "Hello from a microservice on OpenShift!",
                "host": socket.gethostname(),
                "python": platform.python_version(),
                "started_at": START_TIME.isoformat(),
                "now": datetime.now(timezone.utc).isoformat(),
                "path": self.path,
            },
        )

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    print("Starting int-tks-demo on port %d" % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
