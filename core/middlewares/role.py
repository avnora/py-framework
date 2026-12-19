"""AvnoraPy - Role Middleware."""
from typing import Any, Callable


def role_middleware(roles: str | list[str]) -> Callable[..., Any]:
    allowed = [roles] if isinstance(roles, str) else list(roles)

    def mw(req: dict[str, Any], res: dict[str, Any], next_fn: Callable[[], Any]) -> Any:
        user = req.get("user")
        if not user or user.get("role") not in allowed:
            res["status"] = 403
            return {"message": "Forbidden."}
        return next_fn()

    return mw
