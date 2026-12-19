"""AvnoraPy Core - Cache, Event, Security, Validator & Bearer Auth."""
import hashlib
import hmac
import re
import secrets
import time
from typing import Any, Callable


class Cache:
    _store: dict[str, tuple[Any, float]] = {}

    @classmethod
    def put(cls, key: str, val: Any, ttl_sec: int = 300) -> None:
        exp = time.time() + ttl_sec if ttl_sec > 0 else 0.0
        cls._store[key] = (val, exp)

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        item = cls._store.get(key)
        if not item:
            return default
        val, exp = item
        if exp > 0 and time.time() > exp:
            cls._store.pop(key, None)
            return default
        return val

    @classmethod
    def clear(cls) -> None:
        cls._store.clear()


class Event:
    _listeners: dict[str, list[Callable[[Any], Any]]] = {}

    @classmethod
    def listen(cls, name: str, fn: Callable[[Any], Any]) -> None:
        cls._listeners.setdefault(name, []).append(fn)

    @classmethod
    def dispatch(cls, name: str, payload: Any = None) -> int:
        fns = cls._listeners.get(name, [])
        for fn in fns:
            fn(payload)
        return len(fns)

    @classmethod
    def clear(cls) -> None:
        cls._listeners.clear()


class Security:
    @staticmethod
    def sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def hmac_sign(secret: str, msg: str) -> str:
        return hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def hmac_verify(secret: str, msg: str, sig: str) -> bool:
        return hmac.compare_digest(Security.hmac_sign(secret, msg), sig)


class ValidationError(Exception):
    def __init__(self, errors: dict[str, list[str]]) -> None:
        super().__init__("Validation failed.")
        self.errors = errors


def validate(data: dict[str, Any], rules: dict[str, str]) -> dict[str, Any]:
    errors: dict[str, list[str]] = {}
    for field, rule_str in rules.items():
        rule_list = rule_str.split("|")
        val = data.get(field)
        empty = val is None or val == ""
        if "required" not in rule_list and empty:
            continue
        for rule in rule_list:
            name, _, param = rule.partition(":")
            if name == "required" and empty:
                errors.setdefault(field, []).append(f"The {field} field is required.")
            elif name == "email" and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(val)):
                errors.setdefault(field, []).append(f"The {field} must be a valid email.")
            elif name == "min" and len(str(val)) < int(param):
                errors.setdefault(field, []).append(f"The {field} must be at least {param} characters.")
    if errors:
        raise ValidationError(errors)
    return {k: data[k] for k in rules if k in data}


class Auth:
    _tokens: dict[str, dict[str, Any]] = {}

    @classmethod
    def create_token(cls, user: dict[str, Any]) -> str:
        plain = secrets.token_hex(32)
        h = Security.sha256(plain)
        cls._tokens[h] = user
        return f"{user['id']}|{plain}"

    @classmethod
    def user_from_token(cls, bearer: str) -> dict[str, Any] | None:
        raw = bearer[7:] if bearer.startswith("Bearer ") else bearer
        plain = raw.split("|", 1)[1] if "|" in raw else raw
        return cls._tokens.get(Security.sha256(plain))
