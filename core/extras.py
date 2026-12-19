"""AvnoraPy Core - Gate, Queue, Scheduler, Storage, SignedUrl, RateLimiter, Feature, Lang, Health, OpenApi, Sse, Totp."""
import hashlib
import hmac
import json
import secrets
import struct
import time
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse


class Gate:
    _abilities: dict[str, Callable[..., bool]] = {}

    @classmethod
    def define(cls, name: str, fn: Callable[..., bool]) -> None:
        cls._abilities[name] = fn

    @classmethod
    def allows(cls, name: str, user: Any, *args: Any) -> bool:
        fn = cls._abilities.get(name)
        return bool(user and fn and fn(user, *args))


class Queue:
    _jobs: list[tuple[Callable[[Any], Any], Any]] = []

    @classmethod
    def push(cls, fn: Callable[[Any], Any], payload: Any = None) -> int:
        cls._jobs.append((fn, payload))
        return len(cls._jobs)

    @classmethod
    def pending_count(cls) -> int:
        return len(cls._jobs)

    @classmethod
    def work_once(cls) -> bool:
        if not cls._jobs:
            return False
        fn, payload = cls._jobs.pop(0)
        fn(payload)
        return True


class Storage:
    _files: dict[str, str] = {}

    @classmethod
    def put(cls, path: str, content: str) -> None:
        cls._files[path] = content

    @classmethod
    def get(cls, path: str) -> str | None:
        return cls._files.get(path)

    @classmethod
    def exists(cls, path: str) -> bool:
        return path in cls._files

    @classmethod
    def delete(cls, path: str) -> bool:
        return cls._files.pop(path, None) is not None


class SignedUrl:
    @staticmethod
    def create(path: str, secret: str, ttl_sec: int = 600) -> str:
        exp = int(time.time()) + ttl_sec
        base = f"{path}?expires={exp}"
        sig = hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest()
        return f"{base}&signature={sig}"

    @staticmethod
    def verify(url: str, secret: str) -> bool:
        parsed = urlparse(url)
        q = parse_qs(parsed.query)
        exp = int(q.get("expires", ["0"])[0])
        sig = q.get("signature", [""])[0]
        if exp < int(time.time()) or not sig:
            return False
        base = f"{parsed.path}?expires={exp}"
        expected = hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, sig)


class RateLimiter:
    def __init__(self, max_attempts: int) -> None:
        self.max_attempts = max_attempts
        self.hits: dict[str, int] = {}

    def allow(self, key: str) -> bool:
        self.hits[key] = self.hits.get(key, 0) + 1
        return self.hits[key] <= self.max_attempts


class Feature:
    _flags: dict[str, Any] = {}

    @classmethod
    def define(cls, name: str, resolver: Any) -> None:
        cls._flags[name] = resolver

    @classmethod
    def active(cls, name: str, ctx: Any = None) -> bool:
        r = cls._flags.get(name)
        return bool(r(ctx)) if callable(r) else bool(r)


class Lang:
    _locale = "en"
    _dicts: dict[str, dict[str, str]] = {}

    @classmethod
    def load(cls, locale: str, data: dict[str, str]) -> None:
        cls._dicts[locale] = data

    @classmethod
    def get(cls, key: str, **rep: Any) -> str:
        text = cls._dicts.get(cls._locale, {}).get(key, key)
        for k, v in rep.items():
            text = text.replace(f":{k}", str(v))
        return text


class Totp:
    _alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"

    @classmethod
    def generate_secret(cls, length: int = 16) -> str:
        return "".join(secrets.choice(cls._alpha) for _ in range(length))

    @classmethod
    def code(cls, secret: str, time_slice: int | None = None) -> str:
        ts = int(time.time() // 30) if time_slice is None else time_slice
        msg = struct.pack(">Q", ts)
        h = hmac.new(secret.encode(), msg, hashlib.sha1).digest()
        off = h[19] & 0x0F
        val = struct.unpack(">I", h[off : off + 4])[0] & 0x7FFFFFFF
        return str(val % 1000000).zfill(6)

    @classmethod
    def verify(cls, secret: str, code: str) -> bool:
        ts = int(time.time() // 30)
        return any(hmac.compare_digest(cls.code(secret, ts + d), code) for d in (-1, 0, 1))


class Sse:
    @staticmethod
    def format_event(event: str, data: Any, event_id: str | None = None) -> str:
        payload = data if isinstance(data, str) else json.dumps(data)
        prefix = f"id: {event_id}\n" if event_id else ""
        return f"{prefix}event: {event}\ndata: {payload}\n\n"


class OpenApi:
    @staticmethod
    def generate(router: Any, title: str = "AvnoraPy API") -> dict[str, Any]:
        paths: dict[str, dict[str, Any]] = {}
        for method, routes in router.routes.items():
            for p in routes:
                paths.setdefault(p, {})[method] = {"summary": f"{method.upper()} {p}"}
        return {"openapi": "3.0.3", "info": {"title": title}, "paths": paths}


class Health:
    @staticmethod
    def check() -> dict[str, Any]:
        return {"status": "ok"}
