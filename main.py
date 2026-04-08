import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot_app import router
from bot_app.config import get_telegram_token
from bot_app.logging_setup import setup_logging


async def main() -> None:
    setup_logging()
    token = get_telegram_token()
    if not token:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN и не найден token в TOKEN.py")

    bot = Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logging.getLogger(__name__).info("Starting bot polling")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Bot stopped (KeyboardInterrupt)")