"""
Узел проверяльщика (agent_feature.md § 3.1).

Проверяет контекст (curated_findings) и запрос: нормально сформирован, можно ли отвечать.
Возвращает checker_result: can_answer, reason, suggestion.
"""

import json
from typing import Any

from app.config import get_settings
from app.llm import structured_call
from app.prompts.checker import CHECKER_SYSTEM, CHECKER_USER
from app.schemas import AgentState
from app.schemas.agent_outputs import CheckerResult


def checker_node(state: AgentState) -> dict[str, Any]:
    """Проверка подборки: достаточно ли для ответа, есть ли здравый смысл."""
    settings = get_settings()
    model = settings.agent_model("checker")
    user_input = state.get("current_user_input") or ""
    findings = state.get("curated_findings") or {}
    summary = findings.get("summary", "")
    messages = findings.get("messages", [])
    context = summary + "\n\n" + "\n".join(
        (m.get("content_snippet", "") or "")[:300] for m in messages[:15]
    )
    user_msg = CHECKER_USER.format(user_input=user_input, context=context or "(пусто)")

    text = structured_call(model, CHECKER_SYSTEM, user_msg)
    try:
        data = json.loads(text) if isinstance(text, str) else text
        result = CheckerResult.model_validate(data)
    except Exception:
        result = CheckerResult(can_answer=False, reason="Ошибка разбора ответа проверяльщика", suggestion="")
    return {"checker_result": result.model_dump()}
