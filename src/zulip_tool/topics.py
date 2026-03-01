"""Операции с топиками: list_topics."""

from typing import Any

from .client import create_client, get_stream_topics
from .config import ZulipConfig
from .models import Stream, Topic
from .streams import get_stream


def list_topics(
    config: ZulipConfig,
    stream_id: int | str,
    _client: Any = None,
) -> list[Topic]:
    """
    Список топиков в указанном стриме.

    stream_id — числовой ID стрима или имя стрима (строка).
    """
    client = _client or create_client(config)
    if isinstance(stream_id, str):
        stream = get_stream(config, name=stream_id, _client=client)
        sid = stream.id
        stream_name = stream.name
    else:
        sid = stream_id
        stream = get_stream(config, stream_id=sid, _client=client)
        stream_name = stream.name
    raw_topics = get_stream_topics(client, sid)
    return [
        Topic.from_api(t, stream_id=sid, stream_name=stream_name)
        for t in raw_topics
    ]
