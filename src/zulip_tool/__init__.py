"""
Zulip Tool — модуль для работы с Zulip API (chat.fhir.org) как инструмент для LLM.

Использование:

    from zulip_tool import list_streams, list_topics, search_messages

    streams = list_streams()
    topics = list_topics("FHIR")
    messages = search_messages("R4 R5")
"""

from .client import create_client
from .config import ZulipConfig, load_config
from .exceptions import (
    ZulipAuthError,
    ZulipConfigError,
    ZulipNotFoundError,
    ZulipRateLimitError,
    ZulipToolError,
)
from .messages import (
    get_message as _get_message,
    list_messages_in_topic as _list_messages_in_topic,
    search_messages as _search_messages,
)
from .models import Message, SearchResult, Stream, Topic
from .streams import get_stream as _get_stream, list_streams as _list_streams
from .topics import list_topics as _list_topics

__all__ = [
    "ZulipConfig",
    "load_config",
    "create_client",
    "ZulipToolError",
    "ZulipAuthError",
    "ZulipConfigError",
    "ZulipNotFoundError",
    "ZulipRateLimitError",
    "Stream",
    "Topic",
    "Message",
    "SearchResult",
    "list_streams",
    "get_stream",
    "list_topics",
    "search_messages",
    "list_messages_in_topic",
    "get_message",
]

_config_cache: ZulipConfig | None = None
_client_cache = None


def _get_config() -> ZulipConfig:
    global _config_cache
    if _config_cache is None:
        _config_cache = load_config()
    return _config_cache


def _get_client():
    global _client_cache
    if _client_cache is None:
        _client_cache = create_client(_get_config())
    return _client_cache


def list_streams(subscribe_only: bool = False) -> list[Stream]:
    """Список стримов. При subscribe_only=True — только подписанные."""
    return _list_streams(_get_config(), subscribe_only=subscribe_only, _client=_get_client())


def get_stream(stream_id: int | None = None, name: str | None = None) -> Stream:
    """Получить один стрим по id или по имени. Нужен ровно один из параметров."""
    return _get_stream(_get_config(), stream_id=stream_id, name=name, _client=_get_client())


def list_topics(stream_id: int | str) -> list[Topic]:
    """Список топиков в указанном стриме (stream_id — число или имя стрима)."""
    return _list_topics(_get_config(), stream_id, _client=_get_client())


def search_messages(
    query: str,
    stream_id: int | str | None = None,
    topic_name: str | None = None,
    limit: int = 50,
) -> list[Message]:
    """Поиск сообщений по ключевым словам. Опционально — стрим и/или топик."""
    return _search_messages(
        _get_config(),
        query,
        stream_id=stream_id,
        topic_name=topic_name,
        limit=limit,
        _client=_get_client(),
    )


def list_messages_in_topic(
    stream_id: int | str,
    topic_name: str,
    limit: int = 50,
    anchor: str = "newest",
) -> list[Message]:
    """Сообщения в указанном топике (без поиска по тексту)."""
    return _list_messages_in_topic(
        _get_config(),
        stream_id,
        topic_name,
        limit=limit,
        anchor=anchor,
        _client=_get_client(),
    )


def get_message(message_id: int) -> Message:
    """Получить одно сообщение по id."""
    return _get_message(_get_config(), message_id, _client=_get_client())
