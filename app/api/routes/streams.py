"""Эндпоинты стримов: список и один по id/имени."""

from fastapi import APIRouter, Query

from app.api.dependencies import stream_ref
from zulip_tool import get_stream, list_streams
from zulip_tool.models import Stream

router = APIRouter(prefix="/streams", tags=["streams"])


@router.get("", response_model=list[Stream])
def list_streams_endpoint(
    subscribe_only: bool = Query(False, description="Только подписанные стримы"),
) -> list[Stream]:
    """Список стримов. По умолчанию — все доступные, в т.ч. публичные."""
    return list_streams(subscribe_only=subscribe_only)


@router.get("/{stream_id_or_name}", response_model=Stream)
def get_stream_endpoint(stream_id_or_name: str) -> Stream:
    """Один стрим по числовому id или по имени (например: 123 или FHIR)."""
    ref = stream_ref(stream_id_or_name)
    if isinstance(ref, int):
        return get_stream(stream_id=ref)
    return get_stream(name=ref)
