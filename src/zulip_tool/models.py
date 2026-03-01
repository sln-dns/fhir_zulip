"""Типы данных для обмена между слоями и возврата из публичного API."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Stream:
    """Поток (стрим/канал) в Zulip."""

    id: int
    name: str
    description: str
    is_private: bool

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> "Stream":
        return cls(
            id=raw["stream_id"],
            name=raw["name"],
            description=raw.get("description") or "",
            is_private=raw.get("invite_only", False),
        )


@dataclass(frozen=True)
class Topic:
    """Топик (тема) внутри стрима."""

    name: str
    stream_id: int
    stream_name: str
    max_message_id: int | None

    @classmethod
    def from_api(cls, raw: dict[str, Any], stream_id: int, stream_name: str) -> "Topic":
        return cls(
            name=raw["name"],
            stream_id=stream_id,
            stream_name=stream_name,
            max_message_id=raw.get("max_id"),
        )


def _build_message_link(site: str, msg: dict[str, Any]) -> str:
    """Формирует URL на сообщение в веб-интерфейсе Zulip."""
    base = site.rstrip("/")
    msg_type = msg.get("type", "stream")
    if msg_type == "stream":
        stream_name = msg.get("display_recipient")
        if isinstance(stream_name, str):
            stream_part = stream_name
        else:
            stream_part = "unknown"
        topic = (msg.get("subject") or "").replace(" ", "%20")
        msg_id = msg.get("id", "")
        return f"{base}/#narrow/stream/{stream_part}/topic/{topic}/near/{msg_id}"
    # private message
    msg_id = msg.get("id", "")
    return f"{base}/#narrow/dm/near/{msg_id}"


@dataclass(frozen=True)
class Message:
    """Сообщение в Zulip."""

    id: int
    content: str
    sender_name: str
    sender_email: str
    timestamp: int
    stream_name: str
    topic_name: str
    link: str

    @classmethod
    def from_api(cls, raw: dict[str, Any], site: str) -> "Message":
        display_recipient = raw.get("display_recipient", "")
        if isinstance(display_recipient, str):
            stream_name = display_recipient
        else:
            stream_name = ""
        return cls(
            id=raw["id"],
            content=raw.get("content", ""),
            sender_name=raw.get("sender_full_name", ""),
            sender_email=raw.get("sender_email", ""),
            timestamp=raw.get("timestamp", 0),
            stream_name=stream_name,
            topic_name=raw.get("subject", ""),
            link=_build_message_link(site, raw),
        )


@dataclass(frozen=True)
class SearchResult:
    """Результат поиска сообщений с метаданными."""

    messages: list[Message]
    found_oldest: bool
    found_newest: bool
