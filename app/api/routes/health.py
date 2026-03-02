"""Эндпоинт проверки доступности API (без вызова Zulip)."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Проверка доступности API."""
    return {"status": "ok"}
