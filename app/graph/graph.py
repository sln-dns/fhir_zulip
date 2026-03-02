"""
Сборка графа LangGraph (agent_feature.md § 3).

Старт → orchestrator → (need_search? → search_agent → checker → orchestrator с лимитом циклов | → End)
После проверки: can_answer → End с final_response; иначе цикл или ответ с оговоркой.
"""

from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from app.schemas import AgentState
from app.graph.nodes import orchestrator_node, search_agent_node, checker_node


def route_after_orchestrator(state: AgentState) -> Literal["search_agent", "__end__"]:
    """После вызова оркестратора: поиск или конец (уже есть final_response)."""
    if state.get("final_response"):
        return "__end__"
    if state.get("need_search"):
        return "search_agent"
    return "__end__"


def build_graph():
    """Собирает и компилирует граф. Возвращает скомпилированное приложение."""
    workflow = StateGraph(AgentState)

    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("search_agent", search_agent_node)
    workflow.add_node("checker", checker_node)

    workflow.add_edge(START, "orchestrator")
    workflow.add_conditional_edges("orchestrator", route_after_orchestrator, {"search_agent": "search_agent", "__end__": END})
    workflow.add_edge("search_agent", "checker")
    workflow.add_edge("checker", "orchestrator")

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)
