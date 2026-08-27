"""Точка входа MAX-бота."""
import asyncio

import aiohttp

from config import MAX_ADMIN_ID, MAX_BOT_TOKEN
from max_api import MaxAPI, MaxAPIError
from max_app import MaxApp, parse_admin_id
from max_keyboards import main_keyboard
from sheets_monitor import run_monitor


async def poll_updates(app: MaxApp, api: MaxAPI) -> None:
    marker = None
    types = ["bot_started", "message_created", "message_callback"]
    while True:
        try:
            stolen = await api.clear_webhooks()
            if stolen:
                print("Quiethouse снова повесил webhook, снял:", ", ".join(stolen))
            data = await api.get_updates(marker=marker, timeout=30, types=types)
            marker = data.get("marker", marker)
            for update in data.get("updates") or []:
                print(f"MAX событие: {update.get('update_type')}")
                try:
                    await app.handle_update(update)
                except Exception as exc:
                    print(f"Ошибка обработки события MAX: {exc}")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"Ошибка long polling MAX: {exc}")
            await asyncio.sleep(3)


async def main() -> None:
    if not MAX_BOT_TOKEN:
        raise SystemExit("Ошибка: задайте MAX_BOT_TOKEN в .env")

    admin_id = parse_admin_id(MAX_ADMIN_ID)
    if admin_id is None:
        print("Предупреждение: MAX_ADMIN_ID не задан — админ-панель никому не покажется.")

    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        api = MaxAPI(session)
        me = None
        last_error = None
        for attempt in range(1, 11):
            try:
                me = await api.get_me()
                break
            except MaxAPIError as exc:
                if exc.status == 401:
                    raise SystemExit("MAX_BOT_TOKEN неверный. Проверьте токен в .env") from exc
                last_error = exc
                print(f"MAX API ошибка (попытка {attempt}/10): {exc}")
                await asyncio.sleep(3)
            except Exception as exc:
                last_error = exc
                print(f"MAX API нет связи (попытка {attempt}/10): {exc}")
                await asyncio.sleep(3)
        if me is None:
            raise SystemExit(f"MAX API недоступен: {last_error}")
        print(f"MAX-бот запущен: {me.get('name') or me.get('username') or me}")
        removed = await api.clear_webhooks()
        if removed:
            print("Сняты webhook, чтобы работали кнопки:", ", ".join(removed))
        else:
            print("Webhook нет, Long Polling активен")
        if admin_id is not None:
            print(f"MAX Admin ID: {admin_id}")

        app = MaxApp(api, admin_id)

        async def notify_admin(text: str) -> None:
            if admin_id is None:
                return
            await api.send_message(text, user_id=admin_id, fmt="markdown")

        class _Sender:
            async def send_message(self, user_id, text, parse_mode=None):
                await notify_admin(text)

        if admin_id is not None:
            asyncio.create_task(run_monitor(_Sender(), admin_id))
            try:
                await app.send_screen(
                    admin_id,
                    None,
                    "Кнопки навигации. Если снова увидите текст про quiethouse — напишите любое сообщение, меню придёт ещё раз.",
                    main_keyboard(True),
                )
                print(f"Меню отправлено админу {admin_id}")
            except Exception as exc:
                print(f"Не удалось отправить меню админу: {exc}")
        await poll_updates(app, api)


if __name__ == "__main__":
    asyncio.run(main())
