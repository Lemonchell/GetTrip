"""Простейший in-memory кэш для ответов API."""

from datetime import datetime
from typing import Dict, Tuple

_cache: Dict[str, Tuple[datetime, Dict[str, int]]] = {}


def get_cached(key: str, ttl_seconds: int) -> Dict[str, int] | None:
    item = _cache.get(key)
    if not item:
        return None
    cache_time, payload = item
    if (datetime.now() - cache_time).total_seconds() >= ttl_seconds:
        return None
    return payload


def set_cached(key: str, payload: Dict[str, int]) -> None:
    _cache[key] = (datetime.now(), payload)
