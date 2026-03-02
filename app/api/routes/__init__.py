"""Роутеры эндпоинтов. Подключаются в app/main.py."""

from .health import router as health_router
from .streams import router as streams_router
from .topics import router as topics_router
from .messages import router as messages_router
from .ask import router as ask_router

__all__ = ["health_router", "streams_router", "topics_router", "messages_router", "ask_router"]
