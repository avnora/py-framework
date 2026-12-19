"""AvnoraPy - Idempotency Middleware."""
from typing import Any, Callable


def idempotency_middleware(ttl: int = 3600) -> Callable[..., Any]:
    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        if req.get("method", "get").lower() not in {"post", "put", "patch"}:
            return next_fn()
        key = req.get("headers", {}).get("idempotency-key")
        if key:
            req["idempotency_key"] = f"{req.get('method')}:{req.get('path')}:{key}"
            req["idempotency_ttl"] = ttl
        return next_fn()
    return mw
