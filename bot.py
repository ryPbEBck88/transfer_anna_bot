import asyncio

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from dotenv import load_dotenv

from config import ADMIN_ID, BOT_TOKEN
from keyboards import (
    BTN_ADMIN,
    BTN_HELP,
    BTN_MENU,
    BTN_ORDER,
    admin_orders_keyboard,
    delete_order_keyboard,
    get_reply_keyboard,
    sites_inline_keyboard,
)
from sheets_api import can_delete, delete_row
from sheets_monitor import fetch_rows, format_order_text, run_monitor

load_dotenv()

if not BOT_TOKEN:
    raise SystemExit("Ошибка: задайте BOT_TOKEN в .env")

if not ADMIN_ID:
    raise SystemExit("Ошибка: задайте ADMIN_ID в .env")

admin_id = int(ADMIN_ID)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def is_admin(user_id: int) -> bool:
    return user_id == admin_id


def keyboard_for(user_id: int):
    return get_reply_keyboard(is_admin(user_id))


async def send_sites(message: Message, intro: str) -> None:
    sites_kb = sites_inline_keyboard()
    if sites_kb is None:
        await message.reply(
            "Сайты пока не настроены. Задайте SITE_URL или SITE_TRANSFER_URL в .env"
        )
        return
    await message.reply(intro, reply_markup=sites_kb)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.reply(
        f"Привет, {message.from_user.first_name}! Добро пожаловать в бота.\n\n"
        "Нажмите «Заказать трансфер», чтобы открыть сайт и оставить заявку.",
        reply_markup=keyboard_for(message.from_user.id),
    )
    await send_sites(message, "Сайты для заказа:")


@dp.message(F.text == BTN_MENU)
async def main_menu(message: Message):
    await message.reply(
        "Выберите действие:",
        reply_markup=keyboard_for(message.from_user.id),
    )


@dp.message(F.text == BTN_HELP)
async def help_handler(message: Message):
    await message.reply(
        "Этот бот помогает заказать такси до Абхазии.\n\n"
        "🚗 Заказать трансфер — открыть сайты и форму заявки\n"
        "Перезагрузить бота — /start\n"
        "Контакт — +79881891086"
    )


@dp.message(F.text == BTN_ORDER)
async def order_handler(message: Message):
    await send_sites(
        message,
        "Выберите сайт. «Трансфер» — https://abkhazia-transfer.ru/",
    )


@dp.message(F.text == BTN_ADMIN)
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.reply("Выберите:", reply_markup=admin_orders_keyboard())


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

    data_rows = [(i, r) for i, r in enumerate(rows) if r and any(str(c).strip() for c in r)]
    if limit == "5":
        data_rows = data_rows[-5:]
    elif limit == "10":
        data_rows = data_rows[-10:]

    delete_available = can_delete()

    for data_idx, row in data_rows:
        sheet_row = data_idx + 2  # +2: 1=header, 1-based
        text = format_order_text(row)
        kb = delete_order_keyboard(sheet_row) if delete_available else None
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
    asyncio.create_task(run_monitor(bot, admin_id))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
