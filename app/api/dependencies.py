"""Зависимости FastAPI: конфиг, хелперы для эндпоинтов."""

from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings


def stream_ref(stream_id_or_name: str) -> int | str:
    """Для пути streams/{id_or_name}: int если число, иначе имя стрима."""
    return int(stream_id_or_name) if stream_id_or_name.isdigit() else stream_id_or_name


SettingsDep = Annotated[Settings, Depends(get_settings)]
