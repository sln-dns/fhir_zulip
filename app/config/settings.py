"""
Настройки приложения из переменных окружения (.env).

Модели по агентам, Zulip, провайдер ИИ. Новый агент — новая переменная и поле в Settings.
"""

import os
from functools import lru_cache
from typing import Any

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Конфигурация из .env. Не создавать напрямую — использовать get_settings()."""

    # Провайдер ИИ (OpenAI-совместимый API)
    ai_provider_api_key: str = os.getenv("AI_PROVIDER_API_KEY", "")
    ai_provider_url: str = os.getenv("AI_PROVIDER_URL", "").rstrip("/")

    # Модели по агентам (RULES.md, agent_feature.md)
    default_model: str = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
    orchestrator_agent_model: str = os.getenv("ORCHESTRATOR_AGENT_MODEL", "") or os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
    search_agent_model: str = os.getenv("SEARCH_AGENT_MODEL", "") or os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
    checker_agent_model: str = os.getenv("CHECKER_AGENT_MODEL", "") or os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    # Zulip (для zulip_tool и эндпоинтов API)
    zulip_site: str = os.getenv("ZULIP_SITE", "https://chat.fhir.org").rstrip("/")
    zulip_email: str = os.getenv("ZULIP_EMAIL", "")
    zulip_api_key: str = os.getenv("ZULIP_API_KEY", "")

    # Лимиты графа (agent_feature.md)
    max_search_check_cycles: int = int(os.getenv("MAX_SEARCH_CHECK_CYCLES", "10"))
    max_search_tool_calls: int = int(os.getenv("MAX_SEARCH_TOOL_CALLS", "10"))

    # Лимиты pipeline поискового агента (pipeline_search_agent.md § 7.1)
    max_search_queries: int = int(os.getenv("MAX_SEARCH_QUERIES", "5"))
    max_streams_select: int = int(os.getenv("MAX_STREAMS_SELECT", "10"))
    max_topics_total: int = int(os.getenv("MAX_TOPICS_TOTAL", "20"))
    max_messages_per_topic: int = int(os.getenv("MAX_MESSAGES_PER_TOPIC", "30"))
    max_topics_per_stream: int = int(os.getenv("MAX_TOPICS_PER_STREAM", "15"))
    max_llm_calls_per_run: int = int(os.getenv("MAX_LLM_CALLS_PER_RUN", "20"))
    max_zulip_calls_per_run: int = int(os.getenv("MAX_ZULIP_CALLS_PER_RUN", "50"))
    # Размер батча сообщений для оценки релевантности (шаг 5)
    message_eval_batch_size: int = int(os.getenv("MESSAGE_EVAL_BATCH_SIZE", "15"))

    # Логирование (пока в консоль). Включить в .env: LOG_ORCHESTRATOR=true, LOG_SEARCH_AGENT=true
    log_orchestrator: bool = os.getenv("LOG_ORCHESTRATOR", "").lower() in ("1", "true", "yes")
    log_search_agent: bool = os.getenv("LOG_SEARCH_AGENT", "").lower() in ("1", "true", "yes")

    def agent_model(self, agent_name: str) -> str:
        """Модель для агента по имени. Расширяемо: новый агент — новое поле в Settings."""
        mapping: dict[str, str] = {
            "orchestrator": self.orchestrator_agent_model,
            "search_agent": self.search_agent_model,
            "checker": self.checker_agent_model,
        }
        return mapping.get(agent_name, self.default_model)


@lru_cache
def get_settings() -> Settings:
    """Синглтон настроек. Читает .env при первом вызове."""
    return Settings()
