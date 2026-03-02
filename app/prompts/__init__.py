"""Промпты агентов. Один модуль на агента — удобно править и расширять."""

from .checker import CHECKER_SYSTEM, CHECKER_USER
from .orchestrator import ORCHESTRATOR_DECISION_SYSTEM, ORCHESTRATOR_RESPONSE_SYSTEM
from .search_agent import SEARCH_AGENT_SYSTEM

__all__ = [
    "ORCHESTRATOR_DECISION_SYSTEM",
    "ORCHESTRATOR_RESPONSE_SYSTEM",
    "SEARCH_AGENT_SYSTEM",
    "CHECKER_SYSTEM",
    "CHECKER_USER",
]
