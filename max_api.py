"""Клиент MAX Bot API (platform-api2.max.ru)."""
import json
import os
import ssl
from typing import Any

import aiohttp

from config import MAX_API_BASE, MAX_BOT_TOKEN


def _ssl_context() -> ssl.SSLContext:
    """Системные CA + сертификаты Минцифры (нужны для platform-api2.max.ru)."""
    ctx = ssl.create_default_context()
    bundle = os.environ.get("SSL_CERT_FILE", "/etc/ssl/certs/ca-certificates.crt")
    if os.path.exists(bundle):
        ctx.load_verify_locations(cafile=bundle)
    return ctx


class MaxAPIError(RuntimeError):
    def __init__(self, status: int, body: str):
        self.status = status
        self.body = body
        super().__init__(f"MAX API HTTP {status}: {body}")


class MaxAPI:
    def __init__(self, session: aiohttp.ClientSession, token: str | None = None, base: str | None = None):
        self.session = session
        self.token = token or MAX_BOT_TOKEN
        self.base = (base or MAX_API_BASE).rstrip("/")
        self._ssl = _ssl_context()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": self.token,
            "Content-Type": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: aiohttp.ClientTimeout | None = None,
    ) -> Any:
        url = f"{self.base}{path}"
        async with self.session.request(
            method,
            url,
            params=params,
            json=json_body,
            headers=self._headers(),
            timeout=timeout,
            ssl=self._ssl,
        ) as resp:
            text = await resp.text()
            if resp.status >= 400:
                raise MaxAPIError(resp.status, text[:2000])
            if not text:
                return {}
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}

    async def get_me(self) -> dict:
        return await self._request("GET", "/me")

    async def get_updates(
        self,
        marker: int | None = None,
        timeout: int = 30,
        types: list[str] | None = None,
    ) -> dict:
        params: dict[str, Any] = {"limit": 100, "timeout": timeout}
        if marker is not None:
            params["marker"] = marker
        if types:
            params["types"] = ",".join(types)
        client_timeout = aiohttp.ClientTimeout(total=timeout + 20, sock_read=timeout + 20)
        return await self._request(
            "GET",
            "/updates",
            params=params,
            timeout=client_timeout,
        )

    async def send_message(
        self,
        text: str,
        *,
        user_id: int | None = None,
        chat_id: int | None = None,
        attachments: list[dict] | None = None,
        fmt: str | None = "markdown",
    ) -> dict:
        params: dict[str, Any] = {}
        if user_id is not None:
            params["user_id"] = user_id
        if chat_id is not None:
            params["chat_id"] = chat_id
        if not params:
            raise ValueError("Нужен user_id или chat_id")
        body: dict[str, Any] = {"text": text}
        if attachments:
            body["attachments"] = attachments
        if fmt:
            body["format"] = fmt
        return await self._request("POST", "/messages", params=params, json_body=body)

    async def answer(
        self,
        callback_id: str,
        *,
        message: dict | None = None,
        notification: str | None = None,
    ) -> dict:
        body: dict[str, Any] = {}
        if message is not None:
            body["message"] = message
        if notification is not None:
            body["notification"] = notification
        return await self._request(
            "POST",
            "/answers",
            params={"callback_id": callback_id},
            json_body=body,
        )

    async def get_subscriptions(self) -> list[dict]:
        data = await self._request("GET", "/subscriptions")
        return list(data.get("subscriptions") or [])

    async def delete_subscription(self, url: str) -> dict:
        return await self._request("DELETE", "/subscriptions", params={"url": url})

    async def clear_webhooks(self) -> list[str]:
        """Снимает webhook, иначе Long Polling не получает события."""
        removed: list[str] = []
        for item in await self.get_subscriptions():
            url = str(item.get("url") or "")
            if not url:
                continue
            await self.delete_subscription(url)
            removed.append(url)
        return removed

