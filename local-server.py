#!/usr/bin/env python3
"""Local preview server for broadway-overstock-hero.html, with a chat proxy for Sharon.

Run this from the folder that holds the HTML file:

    python server.py
    -> http://localhost:8000/broadway-overstock-hero.html

Why it exists: NVIDIA's chat endpoint does not send CORS headers, so a browser cannot call
it directly from the page (that is what produced "I'm having trouble connecting..."). This
server answers POST /api/chat on the same origin, adds the API key server-side and forwards
the request, so the key no longer has to sit in the HTML.

Stdlib only. Ctrl+C to stop.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"
# Server-side only. Set the NVIDIA_API_KEY environment variable to override.
API_KEY = os.environ.get("NVIDIA_API_KEY", "")
MAX_BODY = 64 * 1024
MAX_TOKENS = 700
UPSTREAM_TIMEOUT = 60


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):  # quieter, single-line log
        sys.stderr.write("  " + (fmt % args) + "\n")

    def end_headers(self):
        if self.path.endswith((".html", ".htm")):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_POST(self):
        if self.path.split("?", 1)[0].rstrip("/") != "/api/chat":
            self.send_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            self._json(400, {"error": "bad request size"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            messages = payload.get("messages")
            if not isinstance(messages, list) or not messages:
                raise ValueError("messages missing")
        except Exception as exc:
            self._json(400, {"error": "invalid JSON: %s" % exc})
            return

        body = {
            "model": MODEL,
            "messages": messages,
            "temperature": float(payload.get("temperature", 0.6)),
            "max_tokens": min(int(payload.get("max_tokens") or 500), MAX_TOKENS),
            "stream": False,
        }
        req = urllib.request.Request(
            NVIDIA_URL,
            data=json.dumps(body).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + API_KEY},
        )
        try:
            with urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT) as resp:
                self._json(resp.status, json.loads(resp.read().decode("utf-8")))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            sys.stderr.write("  NVIDIA HTTP %s: %s\n" % (exc.code, detail))
            self._json(502, {"error": "upstream error", "status": exc.code})
        except Exception as exc:  # timeout, DNS, etc.
            sys.stderr.write("  proxy error: %r\n" % (exc,))
            self._json(502, {"error": "proxy error"})

    def _json(self, status, obj):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description="Serve the Broadway Overstock page and proxy Sharon's chat.")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default 8000)")
    parser.add_argument("--bind", default="127.0.0.1", help="address to bind (default 127.0.0.1, local only)")
    args = parser.parse_args()

    if not API_KEY.startswith("nvapi-"):
        print("! NVIDIA_API_KEY is not set - chat requests will fail until it is.")

    try:
        server = ThreadingHTTPServer((args.bind, args.port), Handler)
    except OSError as exc:
        print("Could not listen on %s:%d - %s" % (args.bind, args.port, exc))
        print("Is something else already using that port? Try: python server.py --port 8001")
        return 1

    print("Broadway Overstock preview server")
    print("  page : http://localhost:%d/broadway-overstock-hero.html" % args.port)
    print("  chat : POST /api/chat -> %s (%s)" % (NVIDIA_URL, MODEL))
    print("  Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
