#!/usr/bin/env python3
"""Local dev server for Ticketdle.

Serves ./site with the SAME security headers production uses (read from
site/staticwebapp.config.json), so a CSP mistake shows up locally, not after deploy.

  python3 tools/serve.py            # http://localhost:8000
  python3 tools/serve.py 9000       # custom port
"""
import functools, http.server, json, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
QUIET = "--quiet" in sys.argv
HEADERS = json.loads((SITE / "staticwebapp.config.json").read_text())["globalHeaders"]


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".json": "application/json", ".svg": "image/svg+xml", ".js": "text/javascript"}

    def end_headers(self):
        for k, v in HEADERS.items():
            self.send_header(k, "no-cache" if k == "Cache-Control" else v)  # never cache while developing
        super().end_headers()

    def log_message(self, fmt, *args):
        if not QUIET:
            super().log_message(fmt, *args)


def make_server(port=8000, quiet=False):
    global QUIET
    QUIET = QUIET or quiet
    handler = functools.partial(Handler, directory=str(SITE))
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)


if __name__ == "__main__":
    port = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8000)
    srv = make_server(port)
    print(f"Ticketdle dev server: http://localhost:{port}/  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
