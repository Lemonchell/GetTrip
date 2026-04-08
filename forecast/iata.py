"""Преобразование названий городов в IATA."""

import re
from typing import Dict

import aiohttp

from .constants import CITY_IATA

AUTOCOMPLETE_URL = "https://autocomplete.travelpayouts.com/places2"
_iata_cache: Dict[str, str] = {}


async def _resolve_iata_from_api(term: str) -> str | None:
    params = {
        "term": term,
        "locale": "ru",
        "types[]": "city",
    }
    timeout = aiohttp.ClientTimeout(total=8)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(AUTOCOMPLETE_URL, params=params) as response:
                if response.status != 200:
                    return None
                payload = await response.json(content_type=None)
                if not isinstance(payload, list) or not payload:
                    return None
                first = payload[0]
                code = first.get("code") if isinstance(first, dict) else None
                if isinstance(code, str) and re.fullmatch(r"[A-Z]{3}", code):
                    return code
    except Exception:  # noqa: BLE001
        return None
    return None


async def city_to_iata(city_or_iata: str) -> str:
    value = (city_or_iata or "").strip()
    if not value:
        return value

    # Уже IATA-код
    if re.fullmatch(r"[A-Za-z]{3}", value):
        return value.upper()

    cache_key = value.lower()
    if cache_key in _iata_cache:
        return _iata_cache[cache_key]

    mapped = CITY_IATA.get(value.lower())
    if mapped:
        _iata_cache[cache_key] = mapped
        return mapped

    resolved = await _resolve_iata_from_api(value)
    if resolved:
        _iata_cache[cache_key] = resolved
        return resolved

    return value.upper()
