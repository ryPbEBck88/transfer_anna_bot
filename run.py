"""Запуск бота внутри Docker: MAX и Telegram вместе, если заданы токены."""
import asyncio

from config import BOT_TOKEN, MAX_BOT_TOKEN


def enabled_platforms(max_token: str | None = None, bot_token: str | None = None) -> list[str]:
    max_token = MAX_BOT_TOKEN if max_token is None else max_token
    bot_token = BOT_TOKEN if bot_token is None else bot_token
    platforms: list[str] = []
    if (max_token or "").strip():
        platforms.append("max")
    if (bot_token or "").strip():
        platforms.append("telegram")
    return platforms


async def _run_max() -> None:
    from max_bot import main as run_max

    await run_max()


async def _run_telegram() -> None:
    import bot as telegram_bot

    await telegram_bot.main()


async def run_bots() -> None:
    platforms = enabled_platforms()
    if not platforms:
        raise SystemExit(
            "Нет токенов: задайте MAX_BOT_TOKEN и/или BOT_TOKEN в окружении контейнера (.env)"
        )

    print("Запуск в Docker:", ", ".join(platforms))
    tasks = []
    if "max" in platforms:
        tasks.append(asyncio.create_task(_run_max(), name="max"))
    if "telegram" in platforms:
        tasks.append(asyncio.create_task(_run_telegram(), name="telegram"))
    await asyncio.gather(*tasks)


def main() -> None:
    asyncio.run(run_bots())


if __name__ == "__main__":
    main()
