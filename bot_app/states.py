"""FSM состояния для пошагового ввода."""

from aiogram.fsm.state import State, StatesGroup


class ForecastForm(StatesGroup):
    origin = State()
    destination = State()
    year = State()
    month = State()

