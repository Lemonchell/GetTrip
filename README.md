# GetTrip

Telegram-бот для подбора выгодных дат перелёта с реальными ценами и ссылками на покупку.

## Возможности

- Реальные цены и deeplink-ссылки через `aviasales/v3/prices_for_dates`
- Пошаговый ввод маршрута и дат
- Быстрый ввод командой
- Логи в консоль и `logs/bot.log` с ротацией

## Быстрый старт (Windows / PowerShell)

1) Установи зависимости:

```bash
pip install aiogram aiohttp
```

2) Создай `.env` по образцу `.env.example` и заполни:

- `TELEGRAM_BOT_TOKEN`
- `TRAVELPAYOUTS_API_KEY`

3) Запуск:

```bash
python main.py
```

## Команды бота

- `/start` — меню
- `/forecast` — пошаговый подбор
- `/forecast MOW AER 2026 6` — быстрый формат
- `/debug_forecast MOW AER 2026 6` — отладка формулы/коридоров (если включается эвристика)
- `/cancel` — отмена ввода

## Важно про секреты

Файлы `.env` и `TOKEN.py` добавлены в `.gitignore`, чтобы ключи случайно не уехали в репозиторий.

# GetTrip