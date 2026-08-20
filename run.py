"""Запуск бота: MAX, если задан MAX_BOT_TOKEN, иначе Telegram."""
import asyncio

from config import BOT_TOKEN, MAX_BOT_TOKEN


def main() -> None:
    if MAX_BOT_TOKEN:
        from max_bot import main as run_max

        asyncio.run(run_max())
        return
    if BOT_TOKEN:
        import bot as telegram_bot

        asyncio.run(telegram_bot.main())
        return
    raise SystemExit("Задайте MAX_BOT_TOKEN (MAX) или BOT_TOKEN (Telegram) в .env")


if __name__ == "__main__":
    main()
