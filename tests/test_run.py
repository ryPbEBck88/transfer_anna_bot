import unittest

from run import enabled_platforms


class EnabledPlatformsTests(unittest.TestCase):
    def test_both_tokens_start_max_and_telegram(self):
        self.assertEqual(
            enabled_platforms("max-token", "tg-token"),
            ["max", "telegram"],
        )

    def test_only_telegram_keeps_working(self):
        self.assertEqual(enabled_platforms("", "tg-token"), ["telegram"])

    def test_only_max(self):
        self.assertEqual(enabled_platforms("max-token", ""), ["max"])

    def test_no_tokens(self):
        self.assertEqual(enabled_platforms("", ""), [])
