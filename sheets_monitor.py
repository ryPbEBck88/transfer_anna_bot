"""
Мониторинг Google Sheets: уведомление админу при добавлении новой строки.
Работает по публичной ссылке (Файл → Опубликовать в Интернете).
"""
import csv
import asyncio
import io
import os
import re

import aiohttp
from dotenv import load_dotenv

load_dotenv()

# ID таблицы или полная ссылка. Таблица должна быть опубликована:
# Файл → Опубликовать в Интернете → лист «Лист1» → CSV → Опубликовать
_spreadsheet_raw = os.getenv(
    "SPREADSHEET_ID", "1K18fUS8XmZDqAA55KroBRDTTtdOzPC4fN2YaxmsHZi4"
).strip()

# Извлекаем ID из полной ссылки, если указана
_match = re.search(r"/d/([a-zA-Z0-9_-]+)", _spreadsheet_raw)
SPREADSHEET_ID = _match.group(1) if _match else _spreadsheet_raw

# gid из ссылки (#gid=123 или ?gid=123) или из .env
_gid_match = re.search(r"[?&#]gid=(\d+)", _spreadsheet_raw)
SHEET_GID = _gid_match.group(1) if _gid_match else os.getenv("SHEET_GID", "0")
POLL_INTERVAL = int(os.getenv("SHEETS_POLL_INTERVAL", "60"))

SHEETS_CSV_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={SHEET_GID}"


async def fetch_rows(session: aiohttp.ClientSession) -> list[list[str]]:
    """Возвращает строки данных (без заголовка)."""
    async with session.get(SHEETS_CSV_URL) as resp:
        if resp.status != 200:
            hint = ""
            if resp.status == 404:
                hint = " Опубликуйте таблицу: Файл → Опубликовать в Интернете."
            raise RuntimeError(f"Ошибка загрузки таблицы: HTTP {resp.status}.{hint}")
        text = await resp.text()
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    return rows[1:] if len(rows) > 1 else []


def format_row_message(row: list) -> str:
    """Форматирует строку таблицы в сообщение для Telegram (уведомление о новом заказе)."""
    return format_order_text(row, prefix="🆕 *Новый заказ трансфера*\n\n")


def format_order_text(row: list, prefix: str = "") -> str:
    """Форматирует строку заказа для отображения."""
    while len(row) < 10:
        row.append("—")
    name, surname, car_type, from_place, to_place, phone, date, time, return_tr, comment = row[:10]
    return (
        f"{prefix}"
        f"👤 *Имя:* {name} {surname}\n"
        f"🚗 *Авто:* {car_type}\n"
        f"📍 *Откуда:* {from_place}\n"
        f"📍 *Куда:* {to_place}\n"
        f"📞 *Телефон:* {phone}\n"
        f"📅 *Дата:* {date}\n"
        f"🕐 *Время:* {time}\n"
        f"🔄 *Обратный:* {return_tr}\n"
        f"💬 *Комментарий:* {comment}"
    )


async def run_monitor(bot, admin_id: int):
    """Фоновая задача: проверяет таблицу и отправляет новые строки админу."""
    last_count = None
    seen_hashes = set()

    async with aiohttp.ClientSession() as session:
        while True:
            try:
                rows = await fetch_rows(session)
                current_count = len(rows)

                if last_count is None:
                    last_count = current_count
                    print("📊 Мониторинг таблицы активен")

                elif current_count > last_count:
                    for i in range(last_count, current_count):
                        row = rows[i] if i < len(rows) else []
                        if not row or all(not str(c).strip() for c in row):
                            continue
                        row_hash = hash(tuple(str(c) for c in row[:10]))
                        if row_hash in seen_hashes:
                            continue
                        seen_hashes.add(row_hash)
                        text = format_row_message(row)
                        try:
                            await bot.send_message(admin_id, text, parse_mode="Markdown")
                        except Exception as e:
                            print(f"Ошибка отправки админу: {e}")

                last_count = current_count
            except Exception as e:
                print(f"Ошибка мониторинга таблицы: {e}")

            await asyncio.sleep(POLL_INTERVAL)
