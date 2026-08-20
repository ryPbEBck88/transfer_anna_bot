"""Клавиатуры: разные для пользователей и админа, кнопки сайтов."""
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from config import SITE_TRANSFER_NAME, SITE_TRANSFER_ORDER_URL, configured_sites

BTN_ORDER = "🚗 Заказать трансфер"
BTN_MENU = "📋 Главное меню"
BTN_HELP = "❓ Помощь"
BTN_ADMIN = "⚙️ Админ-панель"


def get_reply_keyboard(is_admin: bool) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_ORDER)],
        [KeyboardButton(text=BTN_MENU), KeyboardButton(text=BTN_HELP)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def sites_inline_keyboard() -> InlineKeyboardMarkup | None:
    """Кнопки-ссылки на сайты. Для трансфера дополнительно — форма заявки."""
    rows: list[list[InlineKeyboardButton]] = []
    transfer_url = ""

    for name, url in configured_sites():
        rows.append([InlineKeyboardButton(text=f"🌐 {name}", url=url)])
        if name == SITE_TRANSFER_NAME:
            transfer_url = url

    order_url = SITE_TRANSFER_ORDER_URL or transfer_url
    if order_url:
        already = any(
            btn.url.rstrip("/") == order_url.rstrip("/")
            for row in rows
            for btn in row
        )
        if not already:
            rows.append(
                [InlineKeyboardButton(text="📝 Оставить заявку", url=order_url)]
            )

    if not rows:
        return None
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_orders_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Последние 5 заказов", callback_data="orders:5")],
            [InlineKeyboardButton(text="Последние 10 заказов", callback_data="orders:10")],
            [InlineKeyboardButton(text="Все заказы", callback_data="orders:all")],
        ]
    )


def delete_order_keyboard(sheet_row: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"del:{sheet_row}")]
        ]
    )
