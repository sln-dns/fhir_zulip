"""
Узел оркестратора (agent_feature.md § 3.1).

Анализирует запрос, решает need_search, формулирует search_task; после проверки формирует финальный ответ.
Возвращает обновление state. Маршрутизация по need_search и can_answer — в graph.py.
"""

import json
from typing import Any

from app.config import get_settings
from app.llm import structured_call
from app.schemas import AgentState
from app.schemas.agent_outputs import OrchestratorDecision, OrchestratorResponse
from app.prompts.orchestrator import ORCHESTRATOR_DECISION_SYSTEM, ORCHESTRATOR_RESPONSE_SYSTEM


def orchestrator_node(state: AgentState) -> dict[str, Any]:
    """
    Оркестратор: один узел, два режима по state.
    - Если нет curated_findings и нет checker_result — режим «решение о поиске».
    - Если есть checker_result — режим «финальный ответ» (или ещё поиск при can_answer=false).
    """
    settings = get_settings()
    model = settings.agent_model("orchestrator")
    user_input = state.get("current_user_input") or ""

    # Режим 1: только что пришёл запрос — решаем, нужен ли поиск
    if state.get("checker_result") is None and state.get("curated_findings") is None:
        text = structured_call(model, ORCHESTRATOR_DECISION_SYSTEM, f"Запрос пользователя: {user_input}")
        try:
            data = json.loads(text) if isinstance(text, str) else text
            decision = OrchestratorDecision.model_validate(data)
        except Exception:
            decision = OrchestratorDecision(need_search=False, reason="Ошибка разбора ответа")

        # Подстраховка: при длинном или техническом вопросе всегда включать поиск
        tech_keywords = ("validator", "claim", "value set", "mime", "terminology", "snomed", "attachment", "hl7.org", "fhir")
        is_long_or_technical = len(user_input.strip()) > 80 or any(k in user_input.lower() for k in tech_keywords)
        if not decision.need_search and is_long_or_technical:
            decision = OrchestratorDecision(
                need_search=True,
                reason=decision.reason or "Технический/развёрнутый вопрос — ищем в обсуждениях",
                search_task=decision.search_task or user_input[:500].strip(),
                search_plan=decision.search_plan or [],
            )

        log_sink = state.get("log_sink") if isinstance(state.get("log_sink"), list) else None
        line1 = f"[orchestrator] search_task: {decision.search_task or '(пусто)'}"
        line2 = f"[orchestrator] search_plan: {decision.search_plan or []}"
        if log_sink is not None:
            log_sink.append(line1)
            log_sink.append(line2)
        if settings.log_orchestrator:
            print(line1)
            print(line2)

        out: dict[str, Any] = {
            "orchestrator_output": decision.model_dump(),
            "need_search": decision.need_search,
            "search_task": decision.search_task,
            "search_plan": decision.search_plan or [],
        }
        # Если поиск не нужен — сразу формируем ответ и кладём в final_response
        if not decision.need_search:
            answer_text = structured_call(
                model,
                ORCHESTRATOR_RESPONSE_SYSTEM,
                f"Запрос пользователя (поиск не требуется): {user_input}. Ответь кратко и по делу.",
            )
            try:
                data = json.loads(answer_text) if isinstance(answer_text, str) else {}
                response = OrchestratorResponse.model_validate(data) if isinstance(data, dict) else OrchestratorResponse(answer=answer_text, sources=[], caveat="")
            except Exception:
                response = OrchestratorResponse(answer=answer_text or "Принято.", sources=[], caveat="")
            out["final_response"] = response.model_dump()
        return out

    # Режим 2: есть результат проверки — формулируем ответ или решаем ещё поиск
    checker = state.get("checker_result") or {}
    can_answer = checker.get("can_answer", False)
    findings = state.get("curated_findings") or {}
    summary = findings.get("summary", "")
    messages_preview = str(findings.get("messages", []))[:2000]

    if can_answer:
        prompt = f"Запрос: {user_input}\n\nКонтекст (подборка):\n{summary}\n\nСообщения (выдержки):\n{messages_preview}"
        text = structured_call(model, ORCHESTRATOR_RESPONSE_SYSTEM, prompt)
        try:
            data = json.loads(text) if isinstance(text, str) else text
            response = OrchestratorResponse.model_validate(data)
        except Exception:
            response = OrchestratorResponse(answer=text or "Не удалось сформировать ответ.", sources=[], caveat="")
        return {
            "final_response": response.model_dump(),
        }

    # can_answer=false: ответ с оговоркой (suggestion от проверяльщика)
    suggestion = checker.get("suggestion", "")
    msgs = findings.get("messages") or []
    sources = [{"title": m.get("sender", ""), "url": m.get("link", "")} for m in msgs[:5]]
    return {
        "final_response": {
            "answer": f"По текущей подборке однозначно ответить не могу. {suggestion}".strip(),
            "sources": sources,
            "json_snippets": findings.get("json_snippets", []),
            "caveat": checker.get("reason", ""),
        },
    }
