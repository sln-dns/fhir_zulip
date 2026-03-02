"""
Structured output агентов (agent_feature.md § 4).

Все ответы агентов — JSON-совместимые Pydantic-модели. Парсинг и маршрутизация по полям.
"""

from pydantic import BaseModel, Field


# --- Оркестратор: решение о поиске ---


class OrchestratorDecision(BaseModel):
    """Выход оркестратора до вызова поиска: нужен ли поиск и задание."""

    need_search: bool = Field(description="Нужен ли поиск в Zulip")
    reason: str = Field(default="", description="Кратко почему да/нет")
    search_task: str = Field(default="", description="Задание для поискового агента при need_search=true")
    search_plan: list[str] = Field(default_factory=list, description="Подзапросы или шаги при сложном вопросе")


# --- Оркестратор: финальный ответ ---


class OrchestratorResponse(BaseModel):
    """Выход оркестратора после проверки: ответ пользователю."""

    answer: str = Field(description="Итоговый ответ пользователю")
    sources: list[dict[str, str]] = Field(default_factory=list, description="Ссылки: [{title, url}]")
    caveat: str = Field(default="", description="Оговорка при недостаточном контексте")


# --- Поисковый агент: подборка ---


class MessageFinding(BaseModel):
    """Один фрагмент сообщения в подборке."""

    content_snippet: str = ""
    sender: str = ""
    link: str = ""
    message_id: int = 0


class JsonSnippet(BaseModel):
    """Извлечённый JSON из сообщения (FHIR-ресурс, маппинг и т.п.)."""

    content: str = Field(description="Сырой JSON")
    source_url: str = ""
    description: str = ""


class CuratedFindings(BaseModel):
    """Подборка от поискового агента (agent_feature.md § 4.2)."""

    query_used: str = ""
    stream: str = ""
    topic: str = ""
    messages: list[MessageFinding] = Field(default_factory=list)
    json_snippets: list[JsonSnippet] = Field(default_factory=list)
    summary: str = ""
    next_suggested_queries: list[str] = Field(default_factory=list)


# --- Ответы LLM внутри поискового агента (pipeline_search_agent.md § 7) ---


class SearchQueriesOutput(BaseModel):
    """Шаг 1: сгенерированные поисковые запросы."""

    queries: list[str] = Field(default_factory=list, description="Список поисковых фраз")


class StreamSelectionOutput(BaseModel):
    """Шаг 2: выбранные стримы (id или name)."""

    stream_ids: list[int] = Field(default_factory=list, description="ID стримов для поиска")


class TopicSelectionOutput(BaseModel):
    """Шаг 3: выбранные топики по одному стриму."""

    topics: list[str] = Field(default_factory=list, description="Названия топиков")


class MessageRelevanceItem(BaseModel):
    """Один элемент оценки релевантности сообщения (шаг 5)."""

    index: int = Field(description="Индекс сообщения в переданном списке (0-based)")
    relevant: bool = Field(description="Релевантно ли сообщение вопросу")


class MessageRelevanceOutput(BaseModel):
    """Шаг 5: оценка релевантности сообщений и вердикт."""

    relevances: list[MessageRelevanceItem] = Field(default_factory=list)
    verdict: str = Field(default="no", description="yes / no / partial — есть ли в подборке ответ на вопрос")
    summary: str = Field(default="", description="Краткая сводка для curated_findings.summary")


# --- Проверяльщик ---


class CheckerResult(BaseModel):
    """Результат проверки контекста (agent_feature.md § 4.3)."""

    can_answer: bool = Field(description="Можно ли на основе контекста отвечать")
    reason: str = Field(default="", description="Обоснование")
    suggestion: str = Field(default="", description="Что дособрать или как ответить с оговоркой")


# --- Финальный ответ пользователю (в state и API) ---


class FinalResponse(BaseModel):
    """Итог для пользователя (agent_feature.md § 4.4)."""

    answer: str = Field(description="Текст ответа")
    sources: list[dict[str, str]] = Field(default_factory=list)
    json_snippets: list[JsonSnippet] = Field(default_factory=list, description="JSON-примеры для вывода отдельно")
    caveat: str = ""
