"""Сервис гибридного прогноза цен."""

from calendar import monthrange
from datetime import datetime
import re
from statistics import median
from typing import Dict, Optional

from .api_client import fetch_prices_from_api
from .constants import DAY_NAMES_RU, DEFAULT_BASE_PRICE
from .factors import (
    build_explanation,
    get_advance_factor,
    get_day_factor,
    get_holiday_factor,
    get_season_factor,
)
from .iata import city_to_iata


class PriceForecast:
    def __init__(self, api_key: str, use_cache: bool = True):
        self.api_key = api_key.strip() if api_key else ""
        self.use_cache = use_cache

    async def get_forecast(
        self,
        origin_iata: str,
        destination_iata: str,
        year: int,
        month: int,
        current_date: Optional[datetime] = None,
        include_debug: bool = False,
    ) -> Dict[str, object]:
        if current_date is None:
            current_date = datetime.now()

        origin = (origin_iata or "").upper().strip()
        destination = (destination_iata or "").upper().strip()
        if not origin or not destination:
            raise ValueError("origin_iata и destination_iata обязательны")
        if not re.fullmatch(r"[A-Z]{3}", origin) or not re.fullmatch(r"[A-Z]{3}", destination):
            raise ValueError(
                "Не удалось распознать город. Используй IATA-код (например, DXB) "
                "или город из поддерживаемого списка."
            )
        if not (1 <= month <= 12):
            raise ValueError("month должен быть в диапазоне 1..12")

        real_prices = await fetch_prices_from_api(
            api_key=self.api_key,
            origin=origin,
            destination=destination,
            year=year,
            month=month,
            use_cache=self.use_cache,
        )

        real_price_values = [
            int(item["price"]) for item in real_prices.values() if isinstance(item, dict) and item.get("price") is not None
        ]
        avg_real_price = (sum(real_price_values) / len(real_price_values)) if real_price_values else None
        real_count = len(real_prices)
        median_real_price = float(median(real_price_values)) if real_price_values else None
        # При малом числе реальных точек средняя цена сильно шумная.
        # Смешиваем ее с дефолтной базой, чтобы не завышать/занижать прогноз.
        if avg_real_price is None:
            base_price = float(DEFAULT_BASE_PRICE)
        elif real_count == 1:
            base_price = avg_real_price * 0.55 + DEFAULT_BASE_PRICE * 0.45
        elif real_count == 2:
            base_price = avg_real_price * 0.70 + DEFAULT_BASE_PRICE * 0.30
        elif real_count <= 5:
            # Для 3-5 точек берём медиану как более устойчивую к выбросам.
            base_price = median_real_price * 0.85 + DEFAULT_BASE_PRICE * 0.15
        else:
            # При достаточном числе точек также используем медиану как базу.
            base_price = median_real_price

        min_real_price = min(real_price_values) if real_price_values else None
        max_real_price = max(real_price_values) if real_price_values else None
        corridor_low_k = 0.85
        corridor_high_k = 1.25
        if real_count <= 2:
            corridor_low_k = 0.70
            corridor_high_k = 1.45
        elif real_count <= 5:
            corridor_low_k = 0.80
            corridor_high_k = 1.30
        min_corridor_price = (
            int(round(min_real_price * corridor_low_k)) if min_real_price is not None else None
        )
        max_corridor_price = (
            int(round(max_real_price * corridor_high_k)) if max_real_price is not None else None
        )

        total_days = monthrange(year, month)[1]
        merged: list[Dict[str, object]] = []

        for day in range(1, total_days + 1):
            date_obj = datetime(year, month, day)
            date_str = date_obj.strftime("%Y-%m-%d")
            weekday_name = DAY_NAMES_RU[date_obj.weekday()]

            if date_str in real_prices:
                real_item = real_prices.get(date_str, {})
                real_price = int(real_item.get("price"))
                ticket_url = real_item.get("ticket_url")
                if not ticket_url:
                    ticket_url = (
                        f"https://www.aviasales.ru/search/"
                        f"{origin}{date_obj.strftime('%d%m')}{destination}1"
                    )
                merged.append(
                    {
                        "date": date_str,
                        "price": real_price,
                        "day_of_week": weekday_name,
                        "price_type": "real",
                        "explanation": "Реальная цена из Travelpayouts API",
                        "ticket_url": ticket_url,
                    }
                )
                continue

            day_factor = await get_day_factor(date_obj.weekday())
            season_factor = await get_season_factor(date_obj)
            holiday_factor = await get_holiday_factor(date_obj)
            advance_factor = await get_advance_factor(date_obj, current_date)

            raw_multiplier = day_factor * season_factor * holiday_factor * advance_factor
            # Делаем модель менее агрессивной, чтобы прогноз не завышался/занижался.
            stabilized_multiplier = 1 + (raw_multiplier - 1) * 0.75
            stabilized_multiplier = min(1.80, max(0.70, stabilized_multiplier))
            predicted = base_price * stabilized_multiplier
            if min_corridor_price is not None and max_corridor_price is not None:
                predicted = min(max(predicted, min_corridor_price), max_corridor_price)
            # Небольшой детерминированный сдвиг по дню месяца для уникализации цен.
            predicted *= 1 + (date_obj.day * 0.001)
            explanation = await build_explanation(
                date_obj=date_obj,
                day_factor=day_factor,
                season_factor=season_factor,
                holiday_factor=holiday_factor,
                advance_factor=advance_factor,
            )
            row: Dict[str, object] = {
                "date": date_str,
                "price": int(round(predicted)),
                "day_of_week": weekday_name,
                "price_type": "heuristic",
                "explanation": explanation,
                "ticket_url": None,
            }
            if include_debug:
                row["debug"] = {
                    "day_factor": round(day_factor, 3),
                    "season_factor": round(season_factor, 3),
                    "holiday_factor": round(holiday_factor, 3),
                    "advance_factor": round(advance_factor, 3),
                    "raw_multiplier": round(raw_multiplier, 3),
                    "stabilized_multiplier": round(stabilized_multiplier, 3),
                }
            merged.append(row)

        real_rows = sorted(
            [row for row in merged if row.get("price_type") == "real"],
            key=lambda row: int(row["price"]),
        )
        heuristic_rows = sorted(
            [row for row in merged if row.get("price_type") == "heuristic"],
            key=lambda row: int(row["price"]),
        )
        # Сначала показываем реальные цены из API, чтобы выдача была ближе к сайту.
        top_5 = real_rows[:5]
        if len(top_5) < 5:
            top_5.extend(heuristic_rows[: 5 - len(top_5)])
        return {
            "origin_iata": origin,
            "destination_iata": destination,
            "recommendations": top_5,
            "stats": {
                "total_dates_in_month": len(merged),
                "real_prices_count": real_count,
                "heuristic_prices_count": len(merged) - real_count,
                "avg_real_price": int(round(avg_real_price)) if avg_real_price is not None else None,
                "median_real_price": int(round(median_real_price)) if median_real_price is not None else None,
                "base_price_used": int(round(base_price)),
            },
            "debug": {
                "base_price_strategy": (
                    "default"
                    if avg_real_price is None
                    else "blend_55_45"
                    if real_count == 1
                    else "blend_70_30"
                    if real_count == 2
                    else "blend_85_15"
                    if real_count <= 5
                    else "avg_real"
                ),
                "multiplier_stabilization": "1 + (raw - 1) * 0.75, clamp [0.70, 1.80]",
                "real_price_corridor": (
                    f"[{min_corridor_price}, {max_corridor_price}]"
                    if min_corridor_price is not None and max_corridor_price is not None
                    else None
                ),
            }
            if include_debug
            else None,
        }


async def get_best_dates(
    origin_input: str,
    destination_input: str,
    year: int,
    month: int,
    api_key: str,
    current_date: Optional[datetime] = None,
    include_debug: bool = False,
) -> Dict[str, object]:
    origin_iata = await city_to_iata(origin_input)
    destination_iata = await city_to_iata(destination_input)
    forecaster = PriceForecast(api_key=api_key, use_cache=True)
    return await forecaster.get_forecast(
        origin_iata=origin_iata,
        destination_iata=destination_iata,
        year=year,
        month=month,
        current_date=current_date,
        include_debug=include_debug,
    )
