"""Эндпоинт топиков в стриме."""

from fastapi import APIRouter

from app.api.dependencies import stream_ref
from zulip_tool import list_topics
from zulip_tool.models import Topic

router = APIRouter(prefix="/streams", tags=["topics"])


@router.get("/{stream_id_or_name}/topics", response_model=list[Topic])
def list_topics_endpoint(stream_id_or_name: str) -> list[Topic]:
    """Топики в указанном стриме. stream_id_or_name — id или имя стрима."""
    return list_topics(stream_ref(stream_id_or_name))
