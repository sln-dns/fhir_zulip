"""Операции со стримами: list_streams, get_stream."""

from typing import Any

from .client import create_client, get_streams as client_get_streams
from .config import ZulipConfig
from .exceptions import ZulipNotFoundError
from .models import Stream


def list_streams(
    config: ZulipConfig,
    subscribe_only: bool = False,
    _client: Any = None,
) -> list[Stream]:
    """
    Список стримов (потоков).

    При subscribe_only=True возвращаются только стримы, на которые подписан пользователь/бот.
    Иначе — все доступные, в том числе публичные.
    """
    client = _client or create_client(config)
    raw_list = client_get_streams(client, subscribe_only=subscribe_only)
    return [Stream.from_api(s) for s in raw_list]


def get_stream(
    config: ZulipConfig,
    stream_id: int | None = None,
    name: str | None = None,
    _client: Any = None,
) -> Stream:
    """
    Получить один стрим по id или по имени.

    Должен быть задан ровно один из параметров: stream_id или name.
    """
    if (stream_id is None) == (name is None):
        raise ValueError("Укажите ровно один из параметров: stream_id или name")
    client = _client or create_client(config)
    raw_list = client_get_streams(client, subscribe_only=False)
    for s in raw_list:
        if stream_id is not None and s.get("stream_id") == stream_id:
            return Stream.from_api(s)
        if name is not None and s.get("name") == name:
            return Stream.from_api(s)
    raise ZulipNotFoundError(
        f"Стрим не найден: stream_id={stream_id!r}, name={name!r}"
    )
