"""
Состояние графа LangGraph (agent_feature.md § 3.3).

Единый state между узлами. При добавлении агентов добавляются поля под их вход/выход.
Значения — JSON-совместимые; узлы возвращают частичные обновления (dict).
"""

from typing import Any

from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """State графа. total=False — все поля опциональны при обновлении."""

    messages: list[dict[str, Any]]
    current_user_input: str

    orchestrator_output: dict[str, Any] | None
    need_search: bool
    search_task: str
    search_plan: list[str]

    curated_findings: dict[str, Any] | None
    checker_result: dict[str, Any] | None
    final_response: dict[str, Any] | None

    search_check_cycle: int

    # Лог для отдачи на фронт (строки, которые обычно в консоль)
    log_sink: list[str]
