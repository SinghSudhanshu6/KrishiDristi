"""Tiny per-IP rate limiter (PDR section 12). Uses Django's cache."""
import time
from functools import wraps

from django.core.cache import cache
from django.http import JsonResponse


def rate_limit(per_minute):
    def deco(fn):
        @wraps(fn)
        def inner(request, *a, **kw):
            ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "x")).split(",")[0].strip()
            key = f"rl:{fn.__name__}:{ip}:{int(time.time() // 60)}"
            n = cache.get(key, 0) + 1
            cache.set(key, n, 90)
            if n > per_minute:
                return JsonResponse(dict(status="error", error="Too many requests, please slow down"), status=429)
            return fn(request, *a, **kw)
        return inner
    return deco
