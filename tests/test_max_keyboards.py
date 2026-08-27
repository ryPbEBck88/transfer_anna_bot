import unittest
from unittest.mock import patch

import max_keyboards
from max_keyboards import (
    PAYLOAD_ADMIN,
    PAYLOAD_HELP,
    PAYLOAD_MENU,
    PAYLOAD_ORDER,
    admin_orders_keyboard,
    keyboard_payloads,
    keyboard_urls,
    main_keyboard,
    order_keyboard,
)


class MaxKeyboardTests(unittest.TestCase):
    def test_user_keyboard_has_menu_help_order_without_admin(self):
        kb = main_keyboard(is_admin=False)
        payloads = keyboard_payloads(kb)
        self.assertIn(PAYLOAD_MENU, payloads)
        self.assertIn(PAYLOAD_HELP, payloads)
        self.assertIn(PAYLOAD_ORDER, payloads)
        self.assertNotIn(PAYLOAD_ADMIN, payloads)

    def test_admin_keyboard_adds_admin_panel(self):
        kb = main_keyboard(is_admin=True)
        payloads = keyboard_payloads(kb)
        self.assertIn(PAYLOAD_ADMIN, payloads)
        self.assertIn(PAYLOAD_ORDER, payloads)

    def test_transfer_site_link_is_present(self):
        with patch.object(max_keyboards, "SITE_TRANSFER_NAME", "Трансфер"):
            with patch.object(
                max_keyboards,
                "SITE_TRANSFER_ORDER_URL",
                "https://abkhazia-transfer.ru/form.html",
            ):
                with patch.object(
                    max_keyboards,
                    "configured_sites",
                    return_value=[("Трансфер", "https://abkhazia-transfer.ru/")],
                ):
                    urls = keyboard_urls(main_keyboard(False))
        self.assertIn("https://abkhazia-transfer.ru/", urls)
        self.assertIn("https://abkhazia-transfer.ru/form.html", urls)

    def test_first_and_transfer_sites_both_shown(self):
        with patch.object(max_keyboards, "SITE_TRANSFER_NAME", "Трансфер"):
            with patch.object(max_keyboards, "SITE_TRANSFER_ORDER_URL", ""):
                with patch.object(
                    max_keyboards,
                    "configured_sites",
                    return_value=[
                        ("Сайт", "https://first-site.example/"),
                        ("Трансфер", "https://abkhazia-transfer.ru/"),
                    ],
                ):
                    urls = keyboard_urls(order_keyboard(False))
        self.assertIn("https://first-site.example/", urls)
        self.assertIn("https://abkhazia-transfer.ru/", urls)

    def test_link_buttons_are_max_link_type(self):
        kb = main_keyboard(False)
        links = [
            btn
            for row in kb["payload"]["buttons"]
            for btn in row
            if btn["type"] == "link"
        ]
        self.assertTrue(links)
        self.assertTrue(all("url" in btn for btn in links))

    def test_admin_orders_keyboard(self):
        payloads = keyboard_payloads(admin_orders_keyboard())
        self.assertIn("orders:5", payloads)
        self.assertIn("orders:10", payloads)
        self.assertIn("orders:all", payloads)
        self.assertIn(PAYLOAD_MENU, payloads)


if __name__ == "__main__":
    unittest.main()
