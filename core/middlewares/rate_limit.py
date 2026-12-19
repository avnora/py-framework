"""AvnoraPy - Rate Limit Middleware."""
import time
from typing import Any, Callable


def rate_limit_middleware(max_attempts: int = 60, decay_seconds: int = 60) -> Callable[..., Any]:
    hits: dict[str, dict[str, float]] = {}

    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        key = f"{req.get('headers', {}).get('x-forwarded-for', 'local')}:{req.get('path', '/')}"
        now = time.time()
        rec = hits.get(key)
        if not rec or now > rec["reset_at"]:
            rec = {"count": 0.0, "reset_at": now + decay_seconds}
        rec["count"] += 1
        hits[key] = rec
        headers = res.setdefault("headers", {})
        headers["X-RateLimit-Limit"] = str(max_attempts)
        headers["X-RateLimit-Remaining"] = str(max(0, max_attempts - int(rec["count"])))
        if rec["count"] > max_attempts:
            res["status"] = 429
            headers["Retry-After"] = str(max(1, int(rec["reset_at"] - now)))
            return {"message": "Too Many Requests."}
        return next_fn()

    return mw
