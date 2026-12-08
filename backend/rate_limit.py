import sys
import threading
import time

from fastapi import HTTPException, Request, status

from . import config

_rate_lock = threading.Lock()
_rate_buckets: dict[tuple[str, str], list[float]] = {}


def rate_limit(scope: str):
    def dependency(request: Request) -> None:
        main = sys.modules.get("backend.main")
        limits = config.RATE_LIMITS
        if main is not None and getattr(main, "RATE_LIMITS", limits) is not config.RATE_LIMITS:
            limits = main.RATE_LIMITS
        limit, window = limits[scope]
        now = time.monotonic()
        trust_proxy = config.TRUST_PROXY
        if main is not None and getattr(main, "TRUST_PROXY", trust_proxy) != getattr(main, "_INITIAL_TRUST_PROXY", trust_proxy):
            trust_proxy = main.TRUST_PROXY
        if trust_proxy and request.headers.get("x-forwarded-for"):
            client = request.headers["x-forwarded-for"].split(",", 1)[0].strip()
        else:
            client = request.client.host if request.client else "unknown"
        key = (scope, client)
        with _rate_lock:
            for bucket_key, bucket in list(_rate_buckets.items()):
                if not bucket or now - max(bucket) >= window:
                    del _rate_buckets[bucket_key]
            timestamps = [stamp for stamp in _rate_buckets.get(key, []) if now - stamp < window]
            if len(timestamps) >= limit:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded; try again later.")
            timestamps.append(now)
            _rate_buckets[key] = timestamps
    return dependency
