"""aroundme server: static UI + JSON API. Standard library only.

    python3 server.py [port]
"""
import json
import mimetypes
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from categories import public_taxonomy
from recommender import geocode, recommend

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(url.query)
        try:
            if url.path == "/api/categories":
                return self._json(public_taxonomy())
            if url.path == "/api/geocode":
                return self._json({"results": geocode(q.get("q", [""])[0])})
        except (KeyError, ValueError) as e:
            return self._json({"error": f"bad request: {e}"}, 400)
        except Exception as e:
            return self._json({"error": str(e)}, 502)
        self._static(url.path)

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/api/recommend":
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 100_000:
                return self._json({"error": "request too large"}, 413)
            body = json.loads(self.rfile.read(n) or b"{}")
            lat, lon = float(body["lat"]), float(body["lon"])
            radius = min(max(int(body.get("radius", 1000)), 200), 10000)
            return self._json({"results": recommend(lat, lon, radius, body.get("prefs", {}))})
        except (KeyError, ValueError, TypeError) as e:
            return self._json({"error": f"bad request: {e}"}, 400)
        except Exception as e:
            return self._json({"error": str(e)}, 502)

    def _static(self, path):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        full = os.path.realpath(os.path.join(STATIC, rel))
        if not full.startswith(STATIC + os.sep) or not os.path.isfile(full):
            self.send_error(404)
            return
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(full)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s\n" % (fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"aroundme on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
