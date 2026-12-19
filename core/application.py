"""AvnoraPy Core - Application Kernel & WSGI/HTTP Server."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from typing import Any, Callable
from .router import Router
from .validator import ValidationError
from .database import Database


class Application:
    app: "Application | None" = None

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}
        self.router = Router()
        self.db = Database(self.config.get("db_path", ":memory:"))
        self._container: dict[str, Callable[["Application"], Any]] = {}
        Application.app = self

    def bind(self, key: str, resolver: Callable[["Application"], Any]) -> None:
        self._container[key] = resolver

    def singleton(self, key: str, resolver: Callable[["Application"], Any]) -> None:
        instance: list[Any] = []

        def _wrapped(app: "Application") -> Any:
            if not instance:
                instance.append(resolver(app))
            return instance[0]

        self._container[key] = _wrapped

    def make(self, key: str) -> Any:
        if key in self._container:
            return self._container[key](self)
        return None

    def serve(self, host: str = "127.0.0.1", port: int = 7676) -> None:
        app_ref = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self, method: str) -> None:
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else ""
                try:
                    body_data = json.loads(raw_body) if raw_body else {}
                except Exception:
                    body_data = {}
                req = {
                    "method": method,
                    "path": parsed.path,
                    "full_url": self.path,
                    "query": {k: v[0] for k, v in parse_qs(parsed.query).items()},
                    "headers": dict(self.headers),
                    "body": body_data,
                    "params": [],
                }
                res = {"status": 200, "headers": {"X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"}}
                try:
                    out = app_ref.router.resolve(req, res)
                except ValidationError as ve:
                    res["status"] = 422
                    out = {"message": str(ve), "errors": ve.errors}
                body = json.dumps(out).encode("utf-8") if isinstance(out, (dict, list)) else str(out).encode("utf-8")
                ctype = "application/json" if isinstance(out, (dict, list)) else "text/html; charset=utf-8"
                self.send_response(res["status"])
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                for hk, hv in res["headers"].items():
                    self.send_header(hk, hv)
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return

            def do_GET(self) -> None: self._handle("get")
            def do_POST(self) -> None: self._handle("post")
            def do_PUT(self) -> None: self._handle("put")
            def do_PATCH(self) -> None: self._handle("patch")
            def do_DELETE(self) -> None: self._handle("delete")
            def log_message(self, format: str, *args: Any) -> None: return

        class QuietHTTPServer(HTTPServer):
            allow_reuse_address = True
            def handle_error(self, request: Any, client_address: Any) -> None:
                import sys
                exc = sys.exc_info()[1]
                if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
                    return
                super().handle_error(request, client_address)

        import signal
        httpd = QuietHTTPServer((host, port), Handler)
        httpd.timeout = 0.25
        running = [True]

        def _stop(_sig: int, _frame: Any) -> None:
            running[0] = False

        signal.signal(signal.SIGINT, _stop)
        try:
            while running[0]:
                httpd.handle_request()
        finally:
            httpd.server_close()
