"""Обёртка над zulip.Client и маппинг ошибок API."""

from typing import Any

import zulip

from .config import ZulipConfig
from .exceptions import ZulipAuthError, ZulipNotFoundError, ZulipRateLimitError, ZulipToolError


def _check_response(response: dict[str, Any]) -> None:
    """Проверяет ответ API и при ошибке выбрасывает соответствующее исключение."""
    if response.get("result") == "success":
        return
    msg = response.get("msg", "Unknown error")
    code = response.get("code", "")
    if code in ("UNAUTHORIZED", "BAD_REQUEST") or "invalid" in msg.lower() or "auth" in msg.lower():
        raise ZulipAuthError(msg)
    if code == "NOT_FOUND" or "not found" in msg.lower() or "invalid" in msg.lower():
        raise ZulipNotFoundError(msg)
    if "rate limit" in msg.lower() or response.get("retry-after"):
        raise ZulipRateLimitError(msg)
    raise ZulipToolError(msg)


def create_client(config: ZulipConfig) -> zulip.Client:
    """Создаёт и возвращает сконфигурированный zulip.Client."""
    return zulip.Client(
        site=config.site_normalized,
        email=config.email,
        api_key=config.api_key,
    )


def get_streams(client: zulip.Client, subscribe_only: bool = False) -> list[dict[str, Any]]:
    """Возвращает список стримов. При subscribe_only=True — только подписанные."""
    result = client.get_streams(
        include_public=not subscribe_only,
        include_subscribed=True,
    )
    _check_response(result)
    return result.get("streams", [])


def get_stream_topics(client: zulip.Client, stream_id: int) -> list[dict[str, Any]]:
    """Возвращает топики стрима по его ID."""
    result = client.get_stream_topics(stream_id)
    _check_response(result)
    return result.get("topics", [])


def get_messages(
    client: zulip.Client,
    *,
    anchor: str = "newest",
    num_before: int = 50,
    num_after: int = 0,
    narrow: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Запрашивает сообщения с заданным narrow."""
    request: dict[str, Any] = {
        "anchor": anchor,
        "num_before": num_before,
        "num_after": num_after,
    }
    if narrow:
        request["narrow"] = narrow
    result = client.get_messages(request)
    _check_response(result)
    return result
