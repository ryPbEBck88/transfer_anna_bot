"""Настройки бота: сайты и роли."""
import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

# Первый (уже существующий) сайт. Если не задан — кнопка не показывается.
SITE_URL = os.getenv("SITE_URL", "").strip()
SITE_NAME = os.getenv("SITE_NAME", "Сайт").strip() or "Сайт"

# Второй сайт — форма заказа трансфера.
SITE_TRANSFER_URL = os.getenv(
    "SITE_TRANSFER_URL", "https://abkhazia-transfer.ru/"
).strip()
SITE_TRANSFER_NAME = os.getenv("SITE_TRANSFER_NAME", "Трансфер").strip() or "Трансфер"
SITE_TRANSFER_ORDER_URL = os.getenv(
    "SITE_TRANSFER_ORDER_URL", "https://abkhazia-transfer.ru/form.html"
).strip()


def configured_sites() -> list[tuple[str, str]]:
    """Список (название, url) для кнопок. Пустые адреса пропускаются."""
    sites: list[tuple[str, str]] = []
    if SITE_URL:
        sites.append((SITE_NAME, SITE_URL))
    if SITE_TRANSFER_URL:
        sites.append((SITE_TRANSFER_NAME, SITE_TRANSFER_URL))
    return sites
