"""
Клиент для вызова LLM (OpenAI-совместимый API).

Использует AI_PROVIDER_URL и AI_PROVIDER_API_KEY из конфига. Подходит для любого провайдера с OpenAI-совместимым API.
"""

from openai import OpenAI

from app.config import get_settings


def llm_client() -> OpenAI:
    """Клиент OpenAI с base_url и api_key из .env."""
    s = get_settings()
    return OpenAI(api_key=s.ai_provider_api_key, base_url=s.ai_provider_url or None)


def structured_call(model: str, system: str, user: str) -> str:
    """Вызов LLM. Возвращает сырой текст ответа (ожидается JSON — парсим в узлах через Pydantic)."""
    client = llm_client()
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return (resp.choices[0].message.content or "").strip()
