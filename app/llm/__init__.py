"""Клиент LLM (OpenAI-совместимый API). Используется узлами графа."""

from .client import llm_client, structured_call

__all__ = ["llm_client", "structured_call"]
