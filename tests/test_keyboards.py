import unittest
from unittest.mock import patch

from aiogram.types import KeyboardButton

import config
import keyboards


class ConfiguredSitesTests(unittest.TestCase):
    def test_transfer_site_is_always_listed_by_default(self):
        sites = config.configured_sites()
        urls = [url for _, url in sites]
        self.assertTrue(
            any("abkhazia-transfer.ru" in url for url in urls),
            sites,
        )

    def test_first_site_added_when_site_url_set(self):
        with patch.object(config, "SITE_URL", "https://first-site.example/"):
            with patch.object(config, "SITE_NAME", "Первый"):
                with patch.object(config, "SITE_TRANSFER_URL", "https://abkhazia-transfer.ru/"):
                    with patch.object(config, "SITE_TRANSFER_NAME", "Трансфер"):
                        sites = config.configured_sites()
        self.assertEqual(
            sites,
            [
                ("Первый", "https://first-site.example/"),
                ("Трансфер", "https://abkhazia-transfer.ru/"),
            ],
        )

    def test_empty_urls_are_skipped(self):
        with patch.object(config, "SITE_URL", ""):
            with patch.object(config, "SITE_TRANSFER_URL", ""):
                self.assertEqual(config.configured_sites(), [])


class KeyboardTests(unittest.TestCase):
    def test_user_keyboard_has_order_and_no_admin(self):
        kb = keyboards.get_reply_keyboard(is_admin=False)
        texts = [btn.text for row in kb.keyboard for btn in row]
        self.assertIn(keyboards.BTN_ORDER, texts)
        self.assertIn(keyboards.BTN_MENU, texts)
        self.assertIn(keyboards.BTN_HELP, texts)
        self.assertNotIn(keyboards.BTN_ADMIN, texts)
        self.assertTrue(all(isinstance(btn, KeyboardButton) for row in kb.keyboard for btn in row))

    def test_admin_keyboard_has_extra_panel(self):
        kb = keyboards.get_reply_keyboard(is_admin=True)
        texts = [btn.text for row in kb.keyboard for btn in row]
        self.assertIn(keyboards.BTN_ORDER, texts)
        self.assertIn(keyboards.BTN_ADMIN, texts)

    def test_sites_inline_includes_transfer_and_order_form(self):
        with patch.object(keyboards, "SITE_TRANSFER_NAME", "Трансфер"):
            with patch.object(
                keyboards, "SITE_TRANSFER_ORDER_URL", "https://abkhazia-transfer.ru/form.html"
            ):
                with patch.object(
                    keyboards,
                    "configured_sites",
                    return_value=[("Трансфер", "https://abkhazia-transfer.ru/")],
                ):
                    kb = keyboards.sites_inline_keyboard()
        urls = [btn.url for row in kb.inline_keyboard for btn in row]
        texts = [btn.text for row in kb.inline_keyboard for btn in row]
        self.assertIn("https://abkhazia-transfer.ru/", urls)
        self.assertIn("https://abkhazia-transfer.ru/form.html", urls)
        self.assertTrue(any("Трансфер" in text for text in texts))
        self.assertTrue(any("заявк" in text.lower() for text in texts))

    def test_first_and_transfer_sites_both_shown(self):
        with patch.object(keyboards, "SITE_TRANSFER_NAME", "Трансфер"):
            with patch.object(
                keyboards, "SITE_TRANSFER_ORDER_URL", "https://abkhazia-transfer.ru/form.html"
            ):
                with patch.object(
                    keyboards,
                    "configured_sites",
                    return_value=[
                        ("Сайт", "https://first-site.example/"),
                        ("Трансфер", "https://abkhazia-transfer.ru/"),
                    ],
                ):
                    kb = keyboards.sites_inline_keyboard()
        urls = [btn.url for row in kb.inline_keyboard for btn in row]
        self.assertIn("https://first-site.example/", urls)
        self.assertIn("https://abkhazia-transfer.ru/", urls)

    def test_no_sites_returns_none(self):
        with patch.object(keyboards, "SITE_TRANSFER_ORDER_URL", ""):
            with patch.object(keyboards, "configured_sites", return_value=[]):
                self.assertIsNone(keyboards.sites_inline_keyboard())


if __name__ == "__main__":
    unittest.main()
