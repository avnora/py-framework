"""AvnoraPy - Authentication Middleware."""
from typing import Any, Callable


def auth_middleware(options: dict[str, Any] | None = None) -> Callable[..., Any]:
    options = options or {}

    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        if req.get("user"):
            return next_fn()
        if options.get("redirect"):
            res["status"] = 302
            res.setdefault("headers", {})["Location"] = options["redirect"]
            return ""
        res["status"] = 401
        return {"message": "Unauthenticated."}

    return mw
