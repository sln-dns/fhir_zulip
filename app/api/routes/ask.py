"""Эндпоинт запроса к агентам: запуск графа и возврат final_response."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.graph import build_graph

router = APIRouter(tags=["agents"])


class AskRequest(BaseModel):
    """Тело запроса к /ask."""

    message: str = Field(description="Вопрос пользователя")
    thread_id: str | None = Field(default=None, description="Идентификатор треда для истории (опционально)")


class AskResponse(BaseModel):
    """Ответ агентов: final_response из графа + логи для отображения на фронте."""

    answer: str
    sources: list[dict[str, str]] = Field(default_factory=list)
    json_snippets: list[dict] = Field(default_factory=list)
    caveat: str = ""
    logs: list[str] = Field(default_factory=list, description="Строки лога (оркестратор, поисковый агент) для отображения на фронте")


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    """
    Запрос к системе: оркестратор → при необходимости поиск → проверка → ответ.
    Возвращает структурированный ответ (answer, sources, json_snippets, caveat).
    """
    graph = build_graph()
    config = {"configurable": {"thread_id": request.thread_id or "default"}}
    log_sink: list[str] = ["Запрос принят, запуск оркестратора..."]
    initial: dict = {
        "current_user_input": request.message,
        "messages": [],
        "search_check_cycle": 0,
        "log_sink": log_sink,
    }
    try:
        result = graph.invoke(initial, config=config)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Ошибка графа: {e}") from e

    fr = result.get("final_response")
    logs = result.get("log_sink") or []
    if not fr:
        return AskResponse(
            answer="Не удалось сформировать ответ.",
            sources=[],
            json_snippets=[],
            caveat="Граф не вернул final_response.",
            logs=logs,
        )
    return AskResponse(
        answer=fr.get("answer", ""),
        sources=fr.get("sources", []),
        json_snippets=fr.get("json_snippets", []),
        caveat=fr.get("caveat", ""),
        logs=logs,
    )
