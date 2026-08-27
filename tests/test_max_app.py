import unittest
from unittest.mock import AsyncMock, patch

from max_app import (
    MaxApp,
    callback_from_update,
    is_admin,
    parse_admin_id,
    screen_for,
    text_from_update,
    user_id_from_update,
)
from max_keyboards import PAYLOAD_ADMIN, PAYLOAD_MENU, PAYLOAD_ORDER, keyboard_payloads


class FakeAPI:
    def __init__(self):
        self.sent = []
        self.answers = []

    async def send_message(self, text, user_id=None, chat_id=None, attachments=None, fmt=None):
        self.sent.append(
            {
                "text": text,
                "user_id": user_id,
                "chat_id": chat_id,
                "attachments": attachments,
            }
        )

    async def answer(self, callback_id, message=None, notification=None):
        self.answers.append(
            {
                "callback_id": callback_id,
                "message": message,
                "notification": notification,
            }
        )


class ParseTests(unittest.TestCase):
    def test_parse_admin_id(self):
        self.assertEqual(parse_admin_id("42"), 42)
        self.assertIsNone(parse_admin_id(""))
        self.assertIsNone(parse_admin_id("abc"))

    def test_is_admin(self):
        self.assertTrue(is_admin(10, 10))
        self.assertFalse(is_admin(10, 11))
        self.assertFalse(is_admin(10, None))
        self.assertFalse(is_admin(None, 10))

    def test_user_id_from_bot_started(self):
        update = {
            "update_type": "bot_started",
            "chat_id": 7,
            "user": {"user_id": 99, "name": "Иван"},
        }
        self.assertEqual(user_id_from_update(update), 99)

    def test_user_id_from_callback(self):
        update = {
            "update_type": "message_callback",
            "callback": {"callback_id": "cb1", "payload": "menu", "user": {"user_id": 5}},
        }
        self.assertEqual(user_id_from_update(update), 5)
        self.assertEqual(callback_from_update(update), ("menu", "cb1"))

    def test_text_from_message(self):
        update = {"message": {"body": {"text": "/start"}}}
        self.assertEqual(text_from_update(update), "/start")

    def test_admin_screen_hidden_for_user(self):
        self.assertIsNone(screen_for(PAYLOAD_ADMIN, admin=False))
        text, kb = screen_for(PAYLOAD_ADMIN, admin=True)
        self.assertIn("Админ", text)
        self.assertIn("orders:5", keyboard_payloads(kb))


class MaxAppTests(unittest.IsolatedAsyncioTestCase):
    async def test_bot_started_sends_user_keyboard_without_admin(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "bot_started",
                "chat_id": 20,
                "user": {"user_id": 2, "name": "Оля"},
            }
        )
        self.assertEqual(len(api.sent), 1)
        kb = api.sent[0]["attachments"][0]
        self.assertNotIn(PAYLOAD_ADMIN, keyboard_payloads(kb))
        self.assertIn(PAYLOAD_ORDER, keyboard_payloads(kb))
        self.assertIn("Оля", api.sent[0]["text"])
        self.assertIn("2", api.sent[0]["text"])

    async def test_bot_started_shows_admin_panel_for_admin(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=2)
        await app.handle_update(
            {
                "update_type": "bot_started",
                "user": {"user_id": 2, "name": "Админ"},
            }
        )
        kb = api.sent[0]["attachments"][0]
        self.assertIn(PAYLOAD_ADMIN, keyboard_payloads(kb))

    async def test_user_cannot_open_admin_callback(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "message_callback",
                "callback": {
                    "callback_id": "cb-admin",
                    "payload": PAYLOAD_ADMIN,
                    "user": {"user_id": 9},
                },
            }
        )
        self.assertEqual(api.answers[0]["notification"], "Нет доступа")
        self.assertFalse(api.sent)

    async def test_admin_callback_opens_orders_menu(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "message_callback",
                "callback": {
                    "callback_id": "cb-admin",
                    "payload": PAYLOAD_ADMIN,
                    "user": {"user_id": 1},
                },
            }
        )
        message = api.answers[0]["message"]
        payloads = keyboard_payloads(message["attachments"][0])
        self.assertIn("orders:5", payloads)

    async def test_user_cannot_load_orders(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "message_callback",
                "callback": {
                    "callback_id": "cb-orders",
                    "payload": "orders:5",
                    "user": {"user_id": 9},
                },
            }
        )
        self.assertEqual(api.answers[0]["notification"], "Нет доступа")

    async def test_menu_callback_edits_message(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "message_callback",
                "callback": {
                    "callback_id": "cb-menu",
                    "payload": PAYLOAD_MENU,
                    "user": {"user_id": 9},
                },
            }
        )
        self.assertEqual(api.answers[0]["callback_id"], "cb-menu")
        self.assertIn(PAYLOAD_ORDER, keyboard_payloads(api.answers[0]["message"]["attachments"][0]))

    async def test_start_command_shows_welcome(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        await app.handle_update(
            {
                "update_type": "message_created",
                "message": {
                    "sender": {"user_id": 4, "name": "Пётр"},
                    "recipient": {"chat_id": 4},
                    "body": {"text": "/start"},
                },
            }
        )
        self.assertEqual(len(api.sent), 1)
        self.assertIn("Пётр", api.sent[0]["text"])

    async def test_show_orders_sends_formatted_rows(self):
        api = FakeAPI()
        app = MaxApp(api, admin_id=1)
        rows = [["Анна", "Иванова", "седан", "Адлер", "Гагра", "+7", "2026-08-20", "12:00", "Нет", ""]]
        with patch("max_app.fetch_rows", new=AsyncMock(return_value=rows)):
            with patch("max_app.can_delete", return_value=False):
                with patch("max_app.asyncio.sleep", new=AsyncMock()):
                    await app.handle_update(
                        {
                            "update_type": "message_callback",
                            "callback": {
                                "callback_id": "cb-o",
                                "payload": "orders:5",
                                "user": {"user_id": 1},
                            },
                        }
                    )
        texts = [item["text"] for item in api.sent]
        self.assertTrue(any("Анна" in text for text in texts), texts)


if __name__ == "__main__":
    unittest.main()
