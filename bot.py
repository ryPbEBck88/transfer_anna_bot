import asyncio
import os

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from dotenv import load_dotenv

from sheets_monitor import run_monitor, fetch_rows, format_row_message, format_order_text
from sheets_api import delete_row, can_delete

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

if not BOT_TOKEN:
    raise SystemExit("Ошибка: задайте BOT_TOKEN в .env")

if not ADMIN_ID:
    raise SystemExit("Ошибка: задайте ADMIN_ID в .env")

admin_id = int(ADMIN_ID)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def is_admin(user_id: int) -> bool:
    return user_id == admin_id


# Клавиатура для обычных пользователей
user_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📋 Главное меню"), KeyboardButton(text="❓ Помощь")],
    ],
    resize_keyboard=True,
)

# Клавиатура для админа (с дополнительными кнопками)
admin_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📋 Главное меню"), KeyboardButton(text="❓ Помощь")],
        [KeyboardButton(text="⚙️ Админ-панель")],
    ],
    resize_keyboard=True,
)


def get_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    return admin_keyboard if is_admin(user_id) else user_keyboard


@dp.message(CommandStart())
async def cmd_start(message: Message):
    keyboard = get_keyboard(message.from_user.id)
    await message.reply(
        f"Привет, {message.from_user.first_name}! Добро пожаловать в бота.",
        reply_markup=keyboard,
    )


@dp.message(F.text == "📋 Главное меню")
async def main_menu(message: Message):
    keyboard = get_keyboard(message.from_user.id)
    await message.reply("Выберите действие:", reply_markup=keyboard)


@dp.message(F.text == "❓ Помощь")
async def help_handler(message: Message):
    await message.reply(
        "Этот бот помогает заказать такси до Абхазии.\n\n"
        "Перезагрузить бота - /start\n"
        "Контакт - +79881891086"
    )


# Админские кнопки — срабатывают только у админа
@dp.message(F.text == "⚙️ Админ-панель")
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Последние 5 заказов", callback_data="orders:5")],
        [InlineKeyboardButton(text="Последние 10 заказов", callback_data="orders:10")],
        [InlineKeyboardButton(text="Все заказы", callback_data="orders:all")],
    ])
    await message.reply("Выберите:", reply_markup=keyboard)


@dp.callback_query(F.data.startswith("orders:"))
async def show_orders(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer()
        return
    limit = callback.data.split(":")[1]
    await callback.answer()

    try:
        async with aiohttp.ClientSession() as session:
            rows = await fetch_rows(session)
    except Exception as e:
        await callback.message.reply(f"Ошибка загрузки: {e}")
        return

    if not rows:
        await callback.message.reply("Нет заказов.")
        return

    # Фильтруем пустые строки и считаем номера в таблице (строка 1 = заголовок)
    data_rows = [(i, r) for i, r in enumerate(rows) if r and any(str(c).strip() for c in r)]
    if limit == "5":
        data_rows = data_rows[-5:]
    elif limit == "10":
        data_rows = data_rows[-10:]

    delete_available = can_delete()

    for data_idx, row in data_rows:
        sheet_row = data_idx + 2  # +2: 1=header, 1-based
        text = format_order_text(row)

        if delete_available:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"del:{sheet_row}")]
            ])
        else:
            kb = None

        await callback.message.answer(text, parse_mode="Markdown", reply_markup=kb)


@dp.callback_query(F.data.startswith("del:"))
async def delete_order(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer()
        return

    sheet_row = int(callback.data.split(":")[1])
    success = delete_row(sheet_row)

    if success:
        await callback.message.edit_text(
            callback.message.text + "\n\n✅ _Удалено_",
            parse_mode="Markdown",
            reply_markup=None,
        )
    else:
        await callback.answer("Нет доступа к удалению (нужен credentials.json)", show_alert=True)
        return

    await callback.answer("Удалено")


async def main():
    print(f"Бот запущен. Admin ID: {admin_id}")
    # Запуск мониторинга таблицы в фоне
    asyncio.create_task(run_monitor(bot, admin_id))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
