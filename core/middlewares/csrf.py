"""AvnoraPy - CSRF Middleware."""
import hmac
from typing import Any, Callable


def csrf_middleware(except_paths: list[str] | None = None) -> Callable[..., Any]:
    except_paths = except_paths or []

    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        method = req.get("method", "get").lower()
        path = req.get("path", "/")
        if method in {"get", "head", "options"}:
            return next_fn()
        if any(path == p or (p.endswith("*") and path.startswith(p[:-1])) for p in except_paths):
            return next_fn()
        headers = req.get("headers", {})
        expected = req.get("cookies", {}).get("_csrf") or headers.get("x-csrf-token")
        provided = headers.get("x-csrf-token") or req.get("body", {}).get("_token")
        if not expected or not provided or not hmac.compare_digest(str(expected), str(provided)):
            res["status"] = 419
            return {"message": "CSRF token mismatch."}
        return next_fn()
    return mw
