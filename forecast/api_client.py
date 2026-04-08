"""Клиент Travelpayouts API c кэшированием."""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict

import aiohttp

from .cache import get_cached, set_cached
from .constants import CACHE_TTL_SECONDS, TRAVELPAYOUTS_API_URL

logger = logging.getLogger(__name__)
V3_PRICES_FOR_DATES_URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
CHEAP_API_URL = "https://api.travelpayouts.com/v1/prices/cheap"


def build_cache_key(origin: str, destination: str, year: int, month: int) -> str:
    return f"{origin}:{destination}:{year:04d}-{month:02d}"


async def fetch_prices_from_api(
    api_key: str,
    origin: str,
    destination: str,
    year: int,
    month: int,
    use_cache: bool = True,
) -> Dict[str, Dict[str, object]]:
    if not api_key:
        logger.warning("API key отсутствует, реальных цен не будет")
        return {}

    cache_key = build_cache_key(origin, destination, year, month)
    if use_cache:
        cached = get_cached(cache_key, CACHE_TTL_SECONDS)
        if cached is not None:
            return cached

    latest_params = {
        "currency": "rub",
        "origin": origin,
        "destination": destination,
        "period_type": "month",
        "limit": 100,
        "show_to_affiliates": "true",
        "token": api_key,
    }

    prices: Dict[str, Dict[str, object]] = {}
    timeout = aiohttp.ClientTimeout(total=10)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            v3_params = {
                "origin": origin,
                "destination": destination,
                "departure_at": f"{year:04d}-{month:02d}",
                "currency": "rub",
                "sorting": "price",
                "direct": "false",
                "token": api_key,
            }
            async with session.get(V3_PRICES_FOR_DATES_URL, params=v3_params) as response:
                if response.status == 200:
                    payload = await response.json(content_type=None)
                    data = payload.get("data", [])
                    if isinstance(data, list):
                        for item in data:
                            if not isinstance(item, dict):
                                continue
                            departure_at = item.get("departure_at")
                            price = item.get("price")
                            if not departure_at or price is None:
                                continue
                            try:
                                date_str = datetime.fromisoformat(
                                    str(departure_at).replace("Z", "+00:00")
                                ).strftime("%Y-%m-%d")
                                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                                if date_obj.year == year and date_obj.month == month:
                                    relative_link = item.get("link")
                                    ticket_url = (
                                        f"https://www.aviasales.ru{relative_link}"
                                        if isinstance(relative_link, str)
                                        and relative_link.startswith("/")
                                        else None
                                    )
                                    prices[date_str] = {
                                        "price": int(price),
                                        "ticket_url": ticket_url,
                                    }
                            except (TypeError, ValueError):
                                continue
                else:
                    logger.warning("V3 prices_for_dates вернул статус %s", response.status)

            async with session.get(TRAVELPAYOUTS_API_URL, params=latest_params) as response:
                if response.status != 200:
                    logger.error("Travelpayouts latest API вернул статус %s", response.status)
                else:
                    payload = await response.json(content_type=None)
                    data = payload.get("data", [])
                    if not isinstance(data, list):
                        logger.error("Некорректный формат ответа API: data не список")
                    else:
                        for item in data:
                            if not isinstance(item, dict):
                                continue
                            depart_date = item.get("depart_date")
                            value = item.get("value")
                            if not depart_date or value is None:
                                continue
                            try:
                                date_obj = datetime.strptime(depart_date, "%Y-%m-%d")
                                if date_obj.year == year and date_obj.month == month:
                                    if depart_date not in prices:
                                        prices[depart_date] = {
                                            "price": int(value),
                                            "ticket_url": None,
                                        }
                            except (TypeError, ValueError):
                                continue

            # У latest API часто нет полного покрытия на конкретный месяц/год.
            # Если точных дат не нашли, пробуем cheap API с явным departure_at.
            if not prices:
                cheap_params = {
                    "origin": origin,
                    "destination": destination,
                    "departure_at": f"{year:04d}-{month:02d}",
                    "currency": "rub",
                    "token": api_key,
                    "one_way": "true",
                }
                async with session.get(CHEAP_API_URL, params=cheap_params) as response:
                    if response.status == 200:
                        payload = await response.json(content_type=None)
                        data = payload.get("data", {})
                        if isinstance(data, dict):
                            by_destination = data.get(destination, {})
                            if isinstance(by_destination, dict):
                                for _, item in by_destination.items():
                                    if not isinstance(item, dict):
                                        continue
                                    departure_at = item.get("departure_at")
                                    price = item.get("price")
                                    if not departure_at or price is None:
                                        continue
                                    try:
                                        depart_date = datetime.fromisoformat(
                                            str(departure_at).replace("Z", "+00:00")
                                        ).strftime("%Y-%m-%d")
                                        date_obj = datetime.strptime(depart_date, "%Y-%m-%d")
                                        if date_obj.year == year and date_obj.month == month:
                                            if depart_date not in prices:
                                                prices[depart_date] = {
                                                    "price": int(price),
                                                    "ticket_url": None,
                                                }
                                    except (TypeError, ValueError):
                                        continue
                    else:
                        logger.warning("Cheap API вернул статус %s", response.status)
    except asyncio.TimeoutError:
        logger.error("Таймаут при запросе к Travelpayouts API")
        return {}
    except aiohttp.ClientError as exc:
        logger.error("Ошибка HTTP при запросе к API: %s", exc)
        return {}
    except json.JSONDecodeError:
        logger.error("API вернул некорректный JSON")
        return {}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Непредвиденная ошибка API: %s", exc)
        return {}

    if use_cache:
        set_cached(cache_key, prices)
    return prices
