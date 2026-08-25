"""Обработчики MAX-бота: роли, сайты, админ-панель."""
from __future__ import annotations

import asyncio

import aiohttp

from max_keyboards import (
    PAYLOAD_ADMIN,
    PAYLOAD_HELP,
    PAYLOAD_MENU,
    PAYLOAD_ORDER,
    admin_orders_keyboard,
    delete_order_keyboard,
    main_keyboard,
    order_keyboard,
)
from sheets_api import can_delete, delete_row
from sheets_monitor import fetch_rows, format_order_text

HELP_TEXT = (
    "Этот бот помогает заказать такси до Абхазии.\n\n"
    "🚗 Заказать трансфер — открыть сайты и форму заявки\n"
    "Сайт трансфера: https://abkhazia-transfer.ru/\n"
    "Контакт: +79881891086"
)

ORDER_TEXT = (
    "Выберите сайт и оставьте заявку.\n"
    "Трансфер: https://abkhazia-transfer.ru/"
)

MENU_TEXT = "Выберите действие:"


def parse_admin_id(raw: str) -> int | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def is_admin(user_id: int | None, admin_id: int | None) -> bool:
    return user_id is not None and admin_id is not None and user_id == admin_id


def user_id_from_update(update: dict) -> int | None:
    user = update.get("user") or {}
    if user.get("user_id") is not None:
        return int(user["user_id"])

    callback = update.get("callback") or {}
    cb_user = callback.get("user") or {}
    if cb_user.get("user_id") is not None:
        return int(cb_user["user_id"])

    message = update.get("message") or {}
    sender = message.get("sender") or {}
    if sender.get("user_id") is not None:
        return int(sender["user_id"])

    recipient = message.get("recipient") or {}
    if recipient.get("user_id") is not None:
        return int(recipient["user_id"])
    return None


def chat_id_from_update(update: dict) -> int | None:
    if update.get("chat_id") is not None:
        return int(update["chat_id"])
    message = update.get("message") or {}
    recipient = message.get("recipient") or {}
    if recipient.get("chat_id") is not None:
        return int(recipient["chat_id"])
    return None


def user_name_from_update(update: dict) -> str:
    user = update.get("user") or {}
    if user.get("name"):
        return str(user["name"])
    callback = update.get("callback") or {}
    cb_user = callback.get("user") or {}
    if cb_user.get("name"):
        return str(cb_user["name"])
    message = update.get("message") or {}
    sender = message.get("sender") or {}
    return str(sender.get("name") or "гость")


def text_from_update(update: dict) -> str:
    message = update.get("message") or {}
    body = message.get("body") or {}
    return str(body.get("text") or message.get("text") or "").strip()


def callback_from_update(update: dict) -> tuple[str, str]:
    callback = update.get("callback") or {}
    payload = str(callback.get("payload") or update.get("payload") or "")
    callback_id = str(callback.get("callback_id") or "")
    return payload, callback_id


def message_text_from_update(update: dict) -> str:
    return text_from_update(update)


def screen_for(payload: str, admin: bool) -> tuple[str, dict] | None:
    """Текст и клавиатура для основных экранов. None — не этот payload."""
    if payload == PAYLOAD_MENU:
        return MENU_TEXT, main_keyboard(admin)
    if payload == PAYLOAD_HELP:
        return HELP_TEXT, main_keyboard(admin)
    if payload == PAYLOAD_ORDER:
        return ORDER_TEXT, order_keyboard(admin)
    if payload == PAYLOAD_ADMIN:
        if not admin:
            return None
        return "Админ-панель. Выберите:", admin_orders_keyboard()
    return None


class MaxApp:
    def __init__(self, api, admin_id: int | None):
        self.api = api
        self.admin_id = admin_id

    def _admin(self, user_id: int | None) -> bool:
        return is_admin(user_id, self.admin_id)

    async def send_screen(
        self,
        user_id: int | None,
        chat_id: int | None,
        text: str,
        keyboard: dict,
        *,
        callback_id: str | None = None,
    ) -> None:
        message = {"text": text, "attachments": [keyboard], "format": "markdown"}
        if callback_id:
            await self.api.answer(callback_id, message=message)
            return
        await self.api.send_message(
            text,
            user_id=user_id,
            chat_id=None if user_id is not None else chat_id,
            attachments=[keyboard],
            fmt="markdown",
        )

    async def send_welcome(self, update: dict) -> None:
        user_id = user_id_from_update(update)
        chat_id = chat_id_from_update(update)
        name = user_name_from_update(update)
        admin = self._admin(user_id)
        text = (
            f"Привет, {name}! Добро пожаловать в бота.\n\n"
            f"Ваш user_id: `{user_id}`\n"
            "Нажмите «Заказать трансфер», чтобы открыть сайт и оставить заявку."
        )
        print(f"MAX user_id={user_id} name={name} admin={admin}")
        await self.send_screen(user_id, chat_id, text, main_keyboard(admin))

    async def handle_update(self, update: dict) -> None:
        update_type = update.get("update_type")
        if update_type == "bot_started":
            await self.send_welcome(update)
            return
        if update_type == "message_created":
            await self.handle_message(update)
            return
        if update_type == "message_callback":
            await self.handle_callback(update)

    async def handle_message(self, update: dict) -> None:
        text = text_from_update(update).lower()
        user_id = user_id_from_update(update)
        chat_id = chat_id_from_update(update)
        admin = self._admin(user_id)

        if text in {"/start", "start", "начать"}:
            await self.send_welcome(update)
            return
        if text in {"/id", "id"}:
            await self.send_screen(
                user_id,
                chat_id,
                f"Ваш user_id: `{user_id}`",
                main_keyboard(admin),
            )
            return
        if "помощ" in text:
            await self.send_screen(user_id, chat_id, HELP_TEXT, main_keyboard(admin))
            return
        if "заказ" in text or "трансфер" in text:
            await self.send_screen(user_id, chat_id, ORDER_TEXT, order_keyboard(admin))
            return
        if "админ" in text:
            if not admin:
                return
            await self.send_screen(user_id, chat_id, "Админ-панель. Выберите:", admin_orders_keyboard())
            return
        await self.send_screen(user_id, chat_id, MENU_TEXT, main_keyboard(admin))

    async def handle_callback(self, update: dict) -> None:
        payload, callback_id = callback_from_update(update)
        user_id = user_id_from_update(update)
        admin = self._admin(user_id)

        screen = screen_for(payload, admin)
        if payload == PAYLOAD_ADMIN and not admin:
            if callback_id:
                await self.api.answer(callback_id, notification="Нет доступа")
            return
        if screen is not None:
            text, keyboard = screen
            await self.send_screen(user_id, None, text, keyboard, callback_id=callback_id or None)
            return

        if payload.startswith("orders:"):
            if not admin:
                if callback_id:
                    await self.api.answer(callback_id, notification="Нет доступа")
                return
            await self.show_orders(user_id, payload.split(":", 1)[1], callback_id)
            return

        if payload.startswith("del:"):
            if not admin:
                if callback_id:
                    await self.api.answer(callback_id, notification="Нет доступа")
                return
            await self.delete_order(update, payload, callback_id)
            return

        if callback_id:
            await self.api.answer(callback_id)

    async def show_orders(self, user_id: int | None, limit: str, callback_id: str) -> None:
        if callback_id:
            await self.api.answer(
                callback_id,
                message={
                    "text": "Загружаю заказы…",
                    "attachments": [admin_orders_keyboard()],
                },
            )
        try:
            async with aiohttp.ClientSession() as session:
                rows = await fetch_rows(session)
        except Exception as exc:
            if user_id is not None:
                await self.api.send_message(f"Ошибка загрузки: {exc}", user_id=user_id)
            return

        data_rows = [
            (i, r) for i, r in enumerate(rows) if r and any(str(c).strip() for c in r)
        ]
        if limit == "5":
            data_rows = data_rows[-5:]
        elif limit == "10":
            data_rows = data_rows[-10:]

        if not data_rows:
            if user_id is not None:
                await self.api.send_message("Нет заказов.", user_id=user_id, attachments=[admin_orders_keyboard()])
            return

        delete_available = can_delete()
        for data_idx, row in data_rows:
            sheet_row = data_idx + 2
            text = format_order_text(row)
            attachments = [delete_order_keyboard(sheet_row)] if delete_available else None
            if user_id is not None:
                await self.api.send_message(text, user_id=user_id, attachments=attachments, fmt="markdown")
            await asyncio.sleep(0.55)

    async def delete_order(self, update: dict, payload: str, callback_id: str) -> None:
        sheet_row = int(payload.split(":", 1)[1])
        success = delete_row(sheet_row)
        old_text = message_text_from_update(update)
        if success:
            new_text = (old_text + "\n\n✅ Удалено") if old_text else "✅ Удалено"
            if callback_id:
                await self.api.answer(callback_id, message={"text": new_text, "format": "markdown"})
            return
        if callback_id:
            await self.api.answer(
                callback_id,
                notification="Нет доступа к удалению (нужен credentials.json)",
            )
