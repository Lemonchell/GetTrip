"""Конфигурация проекта (чтение ключей и настроек)."""

import os

from TOKEN import token as telegram_token
from TOKEN import travelpayouts_api_key as travelpayouts_key_fallback


def get_telegram_token() -> str:
    return (os.getenv("TELEGRAM_BOT_TOKEN") or telegram_token or "").strip()


def get_travelpayouts_key() -> str:
    return (os.getenv("TRAVELPAYOUTS_API_KEY") or travelpayouts_key_fallback or "").strip()

