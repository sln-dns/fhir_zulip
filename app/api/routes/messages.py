"""Эндпоинты сообщений: поиск, сообщения в топике, одно по id."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import stream_ref
from zulip_tool import get_message, list_messages_in_topic, search_messages
from zulip_tool.models import Message

router = APIRouter(tags=["messages"])


@router.get("/messages/search", response_model=list[Message])
def search_messages_endpoint(
    q: Annotated[str, Query(description="Поисковый запрос")] = "",
    stream_id_or_name: Annotated[str | None, Query(description="Ограничить стримом (id или имя)")] = None,
    topic_name: Annotated[str | None, Query(description="Ограничить топиком")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> list[Message]:
    """Полнотекстовый поиск по сообщениям. Без стрима — по публичным стримам."""
    return search_messages(
        query=q,
        stream_id=stream_id_or_name,
        topic_name=topic_name,
        limit=limit,
    )


@router.get("/streams/{stream_id_or_name}/topics/{topic_name:path}/messages", response_model=list[Message])
def list_topic_messages_endpoint(
    stream_id_or_name: str,
    topic_name: str,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    anchor: Annotated[str, Query(description="newest или oldest")] = "newest",
) -> list[Message]:
    """Сообщения в указанном топике стрима."""
    return list_messages_in_topic(
        stream_ref(stream_id_or_name),
        topic_name,
        limit=limit,
        anchor=anchor,
    )


@router.get("/messages/{message_id}", response_model=Message)
def get_message_endpoint(message_id: int) -> Message:
    """Одно сообщение по числовому id."""
    return get_message(message_id)
