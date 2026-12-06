"""Tiny local development server. Use a production server for deployments."""

import html
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Server:
    """Serve registered static pages and JSON GET endpoints on localhost."""

    def __init__(self, *, host="127.0.0.1", port=8000, log_requests=False):
        if host not in ("127.0.0.1", "localhost"):
            raise ValueError("development Server binds to localhost only")
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
            raise ValueError("port must be an integer from 0 to 65535")
        if not isinstance(log_requests, bool):
            raise TypeError("log_requests must be true or false")
        self.host, self.port = host, port
        self.log_requests = log_requests
        self._routes = {}
        self._httpd = None
        self._thread = None

    def _route(self, path, data, kind):
        if not isinstance(path, str) or not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("route must be an absolute path without query or fragment")
        if path in self._routes:
            raise ValueError(f"duplicate route: {path}")
        self._routes[path] = kind, data

    def page(self, path, text):
        self._route(path, html.escape(text), "page")

    def api(self, path, **data):
        self._route(path, json.dumps(data, ensure_ascii=False, allow_nan=False), "json")

    def start(self, *, background=False):
        if self._httpd is not None:
            raise RuntimeError("server already started")
        routes = dict(self._routes)
        log_requests = self.log_requests

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                if log_requests:
                    super().log_message(format, *args)

            def do_GET(self):
                route = routes.get(self.path)
                if route is None:
                    self.send_error(404)
                    return
                kind, content = route
                body = content.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8" if kind == "json" else "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        address = self._httpd.server_address
        if background:
            self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            self._thread.start()
        else:
            try:
                self._httpd.serve_forever()
            finally:
                self.stop()
        return address

    def stop(self):
        if self._httpd is not None:
            if self._thread is not None:
                self._httpd.shutdown()
                self._thread.join(timeout=5)
                self._thread = None
            self._httpd.server_close()
            self._httpd = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, tb):
        self.stop()
