"""
Точка входа FastAPI (RULES.md, agent_feature.md).

Подключены: конфиг, роутеры (streams, topics, messages, health, ask), статика (фронтенд).
Запуск: uv run uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    health_router,
    streams_router,
    topics_router,
    messages_router,
    ask_router,
)
from zulip_tool import (
    ZulipAuthError,
    ZulipConfigError,
    ZulipNotFoundError,
    ZulipRateLimitError,
    ZulipToolError,
)

app = FastAPI(
    title="FHIR Zulip API",
    description="API к FHIR Community Chat (Zulip) и запросы к агентам (оркестратор, поиск, проверка).",
    version="0.2.0",
)

app.include_router(health_router)
app.include_router(streams_router)
app.include_router(topics_router)
app.include_router(messages_router)
app.include_router(ask_router)

# Фронтенд в отдельной директории frontend/ (RULES.md: HTML + Tailwind + Alpine.js)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def index():
    """Фронтенд из frontend/."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.exception_handler(ZulipConfigError)
def _config_error(_, exc: ZulipConfigError):
    return JSONResponse(status_code=503, content={"detail": str(exc), "code": "config_error"})


@app.exception_handler(ZulipAuthError)
def _auth_error(_, exc: ZulipAuthError):
    return JSONResponse(status_code=401, content={"detail": str(exc), "code": "auth_error"})


@app.exception_handler(ZulipNotFoundError)
def _not_found_error(_, exc: ZulipNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc), "code": "not_found"})


@app.exception_handler(ZulipRateLimitError)
def _rate_limit_error(_, exc: ZulipRateLimitError):
    return JSONResponse(status_code=429, content={"detail": str(exc), "code": "rate_limit"})


@app.exception_handler(ZulipToolError)
def _tool_error(_, exc: ZulipToolError):
    return JSONResponse(status_code=502, content={"detail": str(exc), "code": "tool_error"})
