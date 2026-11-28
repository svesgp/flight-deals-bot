#!/usr/bin/env python3
"""CORS proxy for the Flight Deals Agent (single-file HTML app).

Why this exists
---------------
Browsers block direct fetch() calls to APIs that don't send CORS headers.
Amadeus Self-Service, Duffel, and the z.ai (OpenAI-compatible) LLM endpoint
all fall into that category, so the HTML app cannot call them straight from
the page. This tiny proxy adds the missing CORS headers and forwards the
request verbatim (including your Authorization header) to the real API.

Run it once, locally:

    python proxy.py            # listens on http://127.0.0.1:8788
    python proxy.py 9000       # custom port

Then in the app: open Settings -> "CORS proxy base URL" and enter
    http://127.0.0.1:8788

The app calls:  <proxy base>/<url-encoded target URL>
e.g.  http://127.0.0.1:8788/https%3A%2F%2Fapi.duffel.com%2Fair%2Foffer_requests

Security
--------
- Run it locally only. It forwards whatever the browser sends (including
  your API keys in the Authorization header) straight to the target.
- Do NOT expose this proxy to the public internet.
- It allows any http(s) target; that is intentional so it can also reach
  your LLM endpoint. Keep it on localhost.

No third-party dependencies — standard library only.
"""
import sys
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

LISTEN_HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8788

# Hop-by-hop / host headers we must not blindly copy through.
HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "host", "content-length",
    "origin",
}
# CORS headers we set ourselves on the way back, so drop any the target sent.
DROP_RESP = {
    "access-control-allow-origin", "access-control-allow-methods",
    "access-control-allow-headers", "access-control-expose-headers",
    "access-control-allow-credentials",
}


class Proxy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,PATCH,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Expose-Headers", "*")
        self.send_header("Access-Control-Max-Age", "86400")

    def _target(self):
        path = self.path
        if path.startswith("/"):
            path = path[1:]
        return unquote(path)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _forward(self, method):
        target = self._target()
        if not (target.startswith("http://") or target.startswith("https://")):
            self._err(400, "target must be an absolute http(s) URL, got: " + target[:80])
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        req_headers = {}
        for k, v in self.headers.items():
            if k.lower() not in HOP:
                req_headers[k] = v
        req = urllib.request.Request(target, data=body, method=method, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                self.send_response(resp.status)
                for k, v in resp.getheaders():
                    if k.lower() in HOP or k.lower() in DROP_RESP:
                        continue
                    self.send_header(k, v)
                self._cors()
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            for k, v in e.headers.items():
                if k.lower() in HOP or k.lower() in DROP_RESP:
                    continue
                self.send_header(k, v)
            self._cors()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self._err(502, "proxy error: " + repr(e))

    def _err(self, code, msg):
        try:
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg.encode("utf-8", "replace"))
        except Exception:
            pass

    def do_GET(self):    self._forward("GET")
    def do_POST(self):   self._forward("POST")
    def do_PUT(self):    self._forward("PUT")
    def do_DELETE(self): self._forward("DELETE")
    def do_PATCH(self):  self._forward("PATCH")

    def log_message(self, fmt, *args):
        try:
            sys.stderr.write("  proxy %s %s\n" % (self.command, self._target()[:90]))
        except Exception:
            pass


if __name__ == "__main__":
    server = ThreadingHTTPServer((LISTEN_HOST, PORT), Proxy)
    print("CORS proxy for Flight Deals Agent listening on http://%s:%d" % (LISTEN_HOST, PORT))
    print("Set this URL in the app: Settings -> CORS proxy base URL")
    print("Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
