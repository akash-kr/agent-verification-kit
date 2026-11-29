#!/usr/bin/env python3
"""Serves the bill splitter on 127.0.0.1:$PORT (default 8000). Standard library only."""
import functools
import http.server
import os

HERE = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=HERE))
    print(f"Halves is running at http://127.0.0.1:{port}/", flush=True)
    server.serve_forever()
