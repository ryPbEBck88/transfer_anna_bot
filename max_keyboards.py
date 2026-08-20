"""Inline-клавиатуры MAX: разные для пользователя и админа, кнопки сайтов."""
from config import SITE_TRANSFER_NAME, SITE_TRANSFER_ORDER_URL, configured_sites

PAYLOAD_MENU = "menu"
PAYLOAD_HELP = "help"
PAYLOAD_ORDER = "order"
PAYLOAD_ADMIN = "admin"

BTN_MENU = "📋 Главное меню"
BTN_HELP = "❓ Помощь"
BTN_ORDER = "🚗 Заказать трансфер"
BTN_ADMIN = "⚙️ Админ-панель"


def callback_button(text: str, payload: str) -> dict:
    return {"type": "callback", "text": text, "payload": payload}


def link_button(text: str, url: str) -> dict:
    return {"type": "link", "text": text, "url": url}


def inline_keyboard(rows: list[list[dict]]) -> dict:
    return {"type": "inline_keyboard", "payload": {"buttons": rows}}


def site_link_rows() -> list[list[dict]]:
    rows: list[list[dict]] = []
    transfer_url = ""
    for name, url in configured_sites():
        rows.append([link_button(f"🌐 {name}", url)])
        if name == SITE_TRANSFER_NAME:
            transfer_url = url

    order_url = SITE_TRANSFER_ORDER_URL or transfer_url
    if order_url:
        already = any(
            btn.get("url", "").rstrip("/") == order_url.rstrip("/")
            for row in rows
            for btn in row
        )
        if not already:
            rows.append([link_button("📝 Оставить заявку", order_url)])
    return rows


def role_rows(is_admin: bool) -> list[list[dict]]:
    rows = [
        [callback_button(BTN_MENU, PAYLOAD_MENU), callback_button(BTN_HELP, PAYLOAD_HELP)],
        [callback_button(BTN_ORDER, PAYLOAD_ORDER)],
    ]
    if is_admin:
        rows.append([callback_button(BTN_ADMIN, PAYLOAD_ADMIN)])
    return rows


def main_keyboard(is_admin: bool) -> dict:
    return inline_keyboard(role_rows(is_admin) + site_link_rows())


def order_keyboard(is_admin: bool) -> dict:
    rows = site_link_rows()
    if not rows:
        rows = [[callback_button(BTN_MENU, PAYLOAD_MENU)]]
    else:
        rows.append([callback_button(BTN_MENU, PAYLOAD_MENU)])
        if is_admin:
            rows.append([callback_button(BTN_ADMIN, PAYLOAD_ADMIN)])
    return inline_keyboard(rows)


def admin_orders_keyboard() -> dict:
    return inline_keyboard(
        [
            [callback_button("Последние 5 заказов", "orders:5")],
            [callback_button("Последние 10 заказов", "orders:10")],
            [callback_button("Все заказы", "orders:all")],
            [callback_button(BTN_MENU, PAYLOAD_MENU)],
        ]
    )


def delete_order_keyboard(sheet_row: int) -> dict:
    return inline_keyboard(
        [[callback_button("🗑 Удалить", f"del:{sheet_row}")]]
    )


def keyboard_payloads(keyboard: dict) -> list[str]:
    buttons = keyboard.get("payload", {}).get("buttons", [])
    return [btn.get("payload", "") for row in buttons for btn in row]


def keyboard_urls(keyboard: dict) -> list[str]:
    buttons = keyboard.get("payload", {}).get("buttons", [])
    return [btn.get("url", "") for row in buttons for btn in row if btn.get("type") == "link"]
