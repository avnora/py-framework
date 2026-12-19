"""AvnoraPy Core - Router & Middleware Pipeline (mirrors AvnoraPHP Router)."""
import re
from typing import Any, Callable


class Router:
    def __init__(self) -> None:
        self.routes: dict[str, dict[str, list[Callable[..., Any]]]] = {
            "get": {},
            "post": {},
            "put": {},
            "patch": {},
            "delete": {},
        }
        self.named_routes: dict[str, str] = {}
        self.global_middleware: list[Callable[..., Any]] = []
        self._last_path: str | None = None

    def use(self, mw: Callable[..., Any]) -> "Router":
        self.global_middleware.append(mw)
        return self

    def _add(self, method: str, path: str, *callbacks: Callable[..., Any]) -> "Router":
        norm = path.rstrip("/") or "/"
        self.routes[method][norm] = list(callbacks)
        self._last_path = norm
        return self

    def get(self, path: str, *cb: Callable[..., Any]) -> "Router":
        return self._add("get", path, *cb)

    def post(self, path: str, *cb: Callable[..., Any]) -> "Router":
        return self._add("post", path, *cb)

    def put(self, path: str, *cb: Callable[..., Any]) -> "Router":
        return self._add("put", path, *cb)

    def patch(self, path: str, *cb: Callable[..., Any]) -> "Router":
        return self._add("patch", path, *cb)

    def delete(self, path: str, *cb: Callable[..., Any]) -> "Router":
        return self._add("delete", path, *cb)

    def name(self, route_name: str) -> "Router":
        if self._last_path is not None:
            self.named_routes[route_name] = self._last_path
        return self

    def route(self, route_name: str, **params: Any) -> str:
        if route_name not in self.named_routes:
            raise KeyError(f"Route '{route_name}' is not defined.")
        path = self.named_routes[route_name]
        for k, v in params.items():
            path = path.replace(f"{{{k}}}", str(v))
        return path

    def resolve(self, req: dict[str, Any], res: dict[str, Any]) -> Any:
        method = req.get("method", "get").lower()
        path = req.get("path", "/")
        table = self.routes.get(method, {})
        callbacks = table.get(path)

        if callbacks is None:
            for route_pat, cbs in table.items():
                if "{" not in route_pat:
                    continue
                rx = "^" + re.sub(r"\{([a-zA-Z0-9_]+)\}", r"([a-zA-Z0-9-_]+)", route_pat) + "$"
                m = re.match(rx, path)
                if m:
                    req["params"] = list(m.groups())
                    callbacks = cbs
                    break

        if callbacks is None:
            res["status"] = 404
            return {"message": "Not Found", "path": path}

        stack = [*self.global_middleware, *callbacks]
        idx = 0

        def next_fn() -> Any:
            nonlocal idx
            if idx >= len(stack):
                return None
            fn = stack[idx]
            idx += 1
            return fn(req, res, next_fn)

        return next_fn()
