"""Хэндлеры Telegram-бота (aiogram v3 Router)."""

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot_ui import main_menu, quick_cities_row, texts
from forecast_algorithm import get_best_dates

from .config import get_travelpayouts_key
from .states import ForecastForm

router = Router()
logger = logging.getLogger(__name__)


async def send_forecast(
    message: Message,
    origin: str,
    destination: str,
    year: int,
    month: int,
    include_debug: bool = False,
) -> None:
    api_key = get_travelpayouts_key()
    if not api_key:
        await message.answer(texts.NO_API_KEY, reply_markup=main_menu())
        return

    await message.answer(texts.CALCULATING, reply_markup=main_menu())
    try:
        result = await get_best_dates(
            origin_input=origin,
            destination_input=destination,
            year=year,
            month=month,
            api_key=api_key,
            include_debug=include_debug,
        )
    except ValueError as exc:
        await message.answer(f"Ошибка ввода: {exc}", reply_markup=main_menu())
        return
    except Exception as exc:  # noqa: BLE001
        logger.exception("Ошибка при расчете прогноза: %s", exc)
        await message.answer("Не удалось построить прогноз. Попробуй позже.", reply_markup=main_menu())
        return

    recommendations = result.get("recommendations", [])
    stats = result.get("stats", {})
    if not recommendations:
        await message.answer("Не получилось найти подходящие даты.", reply_markup=main_menu())
        return

    lines = [
        f"Маршрут: *{result.get('origin_iata')} → {result.get('destination_iata')}*",
        f"Топ‑5 на *{month:02d}.{year}*:",
        "",
    ]
    for idx, item in enumerate(recommendations, start=1):
        lines.append(
            f"{idx}. *{item['date']}* ({item['day_of_week']}) — *{item['price']} ₽* "
            f"`{item['price_type']}`"
        )
        lines.append(f"   {item['explanation']}")
        if item.get("ticket_url"):
            lines.append(f"   Ссылка: {item['ticket_url']}")

    lines.extend(
        [
            "",
            "*Статистика:*",
            f"- Всего дат в месяце: {stats.get('total_dates_in_month')}",
            f"- Реальных цен из API: {stats.get('real_prices_count')}",
            f"- Эвристических цен: {stats.get('heuristic_prices_count')}",
            f"- Средняя реальная цена: {stats.get('avg_real_price')}",
        ]
    )

    if include_debug:
        dbg = result.get("debug") or {}
        lines.extend(
            [
                "",
                "Debug:",
                f"- Base strategy: {dbg.get('base_price_strategy')}",
                f"- Corridor: {dbg.get('real_price_corridor')}",
                f"- Multiplier: {dbg.get('multiplier_stabilization')}",
            ]
        )

    await message.answer("\n".join(lines), reply_markup=main_menu())


@router.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(texts.START_TEXT, reply_markup=main_menu())


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(texts.HELP_TEXT, reply_markup=main_menu())


@router.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer(texts.ABOUT_TEXT, reply_markup=main_menu())


@router.message(lambda m: (m.text or "").strip() == "Помощь ℹ️")
async def help_button_handler(message: Message) -> None:
    await help_handler(message)


@router.message(lambda m: (m.text or "").strip() == "О проекте 🧾")
async def about_button_handler(message: Message) -> None:
    await about_handler(message)


@router.message(lambda m: (m.text or "").strip() == "Подобрать даты ✈️")
async def forecast_button_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(ForecastForm.origin)
    await message.answer(texts.ASK_ORIGIN, reply_markup=quick_cities_row())


@router.message(Command("forecast"))
async def forecast_handler(message: Message, state: FSMContext) -> None:
    api_key = get_travelpayouts_key()
    if not api_key:
        await message.answer(texts.NO_API_KEY, reply_markup=main_menu())
        return

    parts = (message.text or "").split()
    if len(parts) == 1:
        await state.clear()
        await state.set_state(ForecastForm.origin)
        await message.answer(texts.ASK_ORIGIN, reply_markup=quick_cities_row())
        return
    if len(parts) != 5:
        await message.answer(texts.BAD_FORMAT, reply_markup=main_menu())
        return

    _, origin, destination, year_raw, month_raw = parts
    try:
        year = int(year_raw)
        month = int(month_raw)
        if not (1 <= month <= 12):
            raise ValueError
    except ValueError:
        await message.answer("Год и месяц должны быть числами, месяц в диапазоне 1..12.", reply_markup=main_menu())
        return

    await send_forecast(message, origin=origin, destination=destination, year=year, month=month)


@router.message(Command("debug_forecast"))
async def debug_forecast_handler(message: Message) -> None:
    parts = (message.text or "").split()
    if len(parts) != 5:
        await message.answer("Используй: /debug_forecast <откуда> <куда> <год> <месяц>", reply_markup=main_menu())
        return
    _, origin, destination, year_raw, month_raw = parts
    try:
        year = int(year_raw)
        month = int(month_raw)
        if not (1 <= month <= 12):
            raise ValueError
    except ValueError:
        await message.answer("Год и месяц должны быть числами, месяц в диапазоне 1..12.", reply_markup=main_menu())
        return

    await send_forecast(
        message,
        origin=origin,
        destination=destination,
        year=year,
        month=month,
        include_debug=True,
    )


@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current is None:
        await message.answer("Сейчас нет активного пошагового ввода.", reply_markup=main_menu())
        return
    await state.clear()
    await message.answer("Пошаговый ввод отменён.", reply_markup=main_menu())


@router.message(lambda m: (m.text or "").strip().lower() == "отмена")
async def cancel_button_handler(message: Message, state: FSMContext) -> None:
    await cancel_handler(message, state)


@router.message(ForecastForm.origin)
async def forecast_origin_handler(message: Message, state: FSMContext) -> None:
    origin = (message.text or "").strip()
    if not origin:
        await message.answer("Введи непустой город/код отправления.", reply_markup=quick_cities_row())
        return
    await state.update_data(origin=origin)
    await state.set_state(ForecastForm.destination)
    await message.answer(texts.ASK_DESTINATION, reply_markup=quick_cities_row())


@router.message(ForecastForm.destination)
async def forecast_destination_handler(message: Message, state: FSMContext) -> None:
    destination = (message.text or "").strip()
    if not destination:
        await message.answer("Введи непустой город/код прибытия.", reply_markup=quick_cities_row())
        return
    await state.update_data(destination=destination)
    await state.set_state(ForecastForm.year)
    await message.answer(texts.ASK_YEAR, reply_markup=main_menu())


@router.message(ForecastForm.year)
async def forecast_year_handler(message: Message, state: FSMContext) -> None:
    year_text = (message.text or "").strip()
    try:
        year = int(year_text)
        if year < 2000 or year > 2100:
            raise ValueError
    except ValueError:
        await message.answer("Год должен быть числом в диапазоне 2000..2100.", reply_markup=main_menu())
        return
    await state.update_data(year=year)
    await state.set_state(ForecastForm.month)
    await message.answer(texts.ASK_MONTH, reply_markup=main_menu())


@router.message(ForecastForm.month)
async def forecast_month_handler(message: Message, state: FSMContext) -> None:
    month_text = (message.text or "").strip()
    try:
        month = int(month_text)
        if not (1 <= month <= 12):
            raise ValueError
    except ValueError:
        await message.answer("Месяц должен быть числом в диапазоне 1..12.", reply_markup=main_menu())
        return

    data = await state.get_data()
    await state.clear()
    await send_forecast(
        message,
        origin=str(data.get("origin", "")),
        destination=str(data.get("destination", "")),
        year=int(data.get("year")),
        month=month,
    )

