"""AvnoraPy - CORS Middleware."""
from typing import Any, Callable


def cors_middleware(origin: str = "*", methods: str = "GET, POST, PUT, PATCH, DELETE, OPTIONS", headers: str = "Content-Type, Authorization, X-Requested-With, X-CSRF-TOKEN") -> Callable[..., Any]:
    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        h = res.setdefault("headers", {})
        h["Access-Control-Allow-Origin"] = origin
        h["Access-Control-Allow-Methods"] = methods
        h["Access-Control-Allow-Headers"] = headers
        if req.get("method", "get").lower() == "options":
            res["status"] = 204
            return ""
        return next_fn()
    return mw
