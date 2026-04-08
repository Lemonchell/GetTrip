"""Клавиатуры бота."""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Подобрать даты ✈️")],
            [KeyboardButton(text="Помощь ℹ️"), KeyboardButton(text="О проекте 🧾")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие…",
    )


def quick_cities_row() -> ReplyKeyboardMarkup:
    # Упрощённая клавиатура для ввода городов
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Москва"),
                KeyboardButton(text="Санкт-Петербург"),
                KeyboardButton(text="Сочи"),
            ],
            [KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Можно выбрать кнопкой или написать текстом…",
    )
