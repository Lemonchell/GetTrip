"""Эвристические коэффициенты и объяснения."""

from datetime import datetime

from .constants import DAY_FACTORS, DAY_NAMES_RU, SEASON_FACTORS


async def get_day_factor(weekday: int) -> float:
    return DAY_FACTORS[weekday]


async def get_season_factor(date_obj: datetime) -> float:
    if date_obj.month == 12 and date_obj.day >= 20:
        return 1.50
    return SEASON_FACTORS.get(date_obj.month, 1.00)


async def get_holiday_factor(date_obj: datetime) -> float:
    month = date_obj.month
    day = date_obj.day
    if month == 1 and 1 <= day <= 8:
        return 2.00
    if month == 2 and day == 23:
        return 1.50
    if month == 3 and day == 8:
        return 1.50
    if month == 5 and 1 <= day <= 9:
        return 1.60
    if month == 6 and day == 12:
        return 1.40
    if month == 11 and day == 4:
        return 1.30
    return 1.00


async def get_advance_factor(departure_date: datetime, current_date: datetime) -> float:
    days_before = (departure_date.date() - current_date.date()).days
    if days_before <= 0:
        return 1.55
    if days_before < 7:
        # 1..6 дней: от 1.45 до 1.30
        return 1.45 - days_before * 0.03
    if days_before < 30:
        # 7..29 дней: от 1.20 к 1.00
        return 1.20 - (days_before - 7) * (0.20 / 23)
    if days_before < 60:
        # 30..59 дней: от 0.95 к 0.86
        return 0.95 - (days_before - 30) * (0.09 / 30)
    # 60+ дней: плавно дешевле, но не ниже 0.78
    return max(0.78, 0.86 - (days_before - 60) * 0.0009)


async def build_explanation(
    date_obj: datetime,
    day_factor: float,
    season_factor: float,
    holiday_factor: float,
    advance_factor: float,
) -> str:
    parts: list[str] = []
    weekday_name = DAY_NAMES_RU[date_obj.weekday()]

    if day_factor < 1.0:
        parts.append(f"{weekday_name} обычно дешевле")
    elif day_factor > 1.0:
        parts.append(f"{weekday_name} обычно дороже")

    if holiday_factor > 1.0:
        parts.append("праздничная дата повышает спрос")
    else:
        if season_factor >= 1.25:
            parts.append("высокий сезон")
        elif season_factor <= 0.95:
            parts.append("низкий сезон")

    if advance_factor <= 0.90:
        parts.append("раннее бронирование снижает цену")
    elif advance_factor >= 1.20:
        parts.append("позднее бронирование повышает цену")

    return "; ".join(parts) if parts else "Эвристическая цена без выраженных факторов"
