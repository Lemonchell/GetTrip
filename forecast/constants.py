"""Константы и справочные данные для прогноза."""

from typing import Dict, List

TRAVELPAYOUTS_API_URL = "http://api.travelpayouts.com/v2/prices/latest"
CACHE_TTL_SECONDS = 3600
DEFAULT_BASE_PRICE = 5000

CITY_IATA: Dict[str, str] = {
    "москва": "MOW",
    "санкт-петербург": "LED",
    "спб": "LED",
    "сочи": "AER",
    "калининград": "KGD",
    "казань": "KZN",
    "екатеринбург": "SVX",
    "новосибирск": "OVB",
    "владивосток": "VVO",
    "краснодар": "KRR",
    "минеральные воды": "MRV",
    "самара": "KUF",
    "омск": "OMS",
    "тюмень": "TJM",
    "иркутск": "IKT",
    "дубай": "DXB",
    "дубаи": "DXB",
    "dubai": "DXB",
    "дубай (оаэ)": "DXB",
}

DAY_FACTORS: List[float] = [1.00, 0.85, 0.85, 0.95, 1.20, 1.15, 1.20]
DAY_NAMES_RU: List[str] = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]

SEASON_FACTORS: Dict[int, float] = {
    1: 1.20,
    2: 1.00,
    3: 1.00,
    4: 1.00,
    5: 1.25,
    6: 1.30,
    7: 1.40,
    8: 1.40,
    9: 1.00,
    10: 0.95,
    11: 0.90,
    12: 1.30,
}
