"""Операции с сообщениями: search_messages, list_messages_in_topic, get_message."""

from typing import Any

from .client import create_client, get_messages
from .config import ZulipConfig
from .exceptions import ZulipNotFoundError
from .models import Message, SearchResult
from .streams import get_stream


def _narrow_search(
    query: str,
    stream_id: int | str | None = None,
    topic_name: str | None = None,
    use_public: bool = True,
) -> list[dict[str, Any]]:
    """Собирает narrow для поиска."""
    narrow: list[dict[str, Any]] = []
    if use_public and stream_id is None:
        narrow.append({"operator": "channels", "operand": "public"})
    if stream_id is not None:
        if isinstance(stream_id, str):
            narrow.append({"operator": "channel", "operand": stream_id})
        else:
            narrow.append({"operator": "channel", "operand": stream_id})
    if topic_name:
        narrow.append({"operator": "topic", "operand": topic_name})
    if query.strip():
        narrow.append({"operator": "search", "operand": query.strip()})
    return narrow


def search_messages(
    config: ZulipConfig,
    query: str,
    stream_id: int | str | None = None,
    topic_name: str | None = None,
    limit: int = 50,
    _client: Any = None,
) -> list[Message]:
    """
    Поиск сообщений по ключевым словам.

    Опционально можно сузить по стриму и/или топику.
    Если стрим не задан, поиск идёт по публичным стримам (channels: public).
    """
    client = _client or create_client(config)
    narrow = _narrow_search(query, stream_id=stream_id, topic_name=topic_name, use_public=True)
    result = get_messages(
        client,
        anchor="newest",
        num_before=min(limit, 5000),
        num_after=0,
        narrow=narrow if narrow else None,
    )
    messages = result.get("messages", [])
    return [Message.from_api(m, config.site_normalized) for m in messages]


def list_messages_in_topic(
    config: ZulipConfig,
    stream_id: int | str,
    topic_name: str,
    limit: int = 50,
    anchor: str = "newest",
    _client: Any = None,
) -> list[Message]:
    """
    Сообщения в указанном топике (без полнотекстового поиска).

    stream_id — id или имя стрима, topic_name — название топика.
    """
    client = _client or create_client(config)
    if isinstance(stream_id, str):
        stream = get_stream(config, name=stream_id, _client=client)
        sid: int | str = stream.id
        narrow = [
            {"operator": "channel", "operand": stream_id},
            {"operator": "topic", "operand": topic_name},
        ]
    else:
        sid = stream_id
        stream = get_stream(config, stream_id=stream_id, _client=client)
        narrow = [
            {"operator": "channel", "operand": stream_id},
            {"operator": "topic", "operand": topic_name},
        ]
    result = get_messages(
        client,
        anchor=anchor,
        num_before=min(limit, 5000),
        num_after=0,
        narrow=narrow,
    )
    raw = result.get("messages", [])
    return [Message.from_api(m, config.site_normalized) for m in raw]


def get_message(
    config: ZulipConfig,
    message_id: int,
    _client: Any = None,
) -> Message:
    """Получить одно сообщение по id."""
    client = _client or create_client(config)
    result = get_messages(
        client,
        anchor="newest",
        num_before=5000,
        num_after=0,
        narrow=[{"operator": "id", "operand": message_id}],
    )
    messages = result.get("messages", [])
    for m in messages:
        if m.get("id") == message_id:
            return Message.from_api(m, config.site_normalized)
    raise ZulipNotFoundError(f"Сообщение с id={message_id} не найдено.")
