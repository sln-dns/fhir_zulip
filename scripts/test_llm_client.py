#!/usr/bin/env python3
"""
Проверка клиента LLM (app/llm/client.py).

Требует в .env: AI_PROVIDER_API_KEY, AI_PROVIDER_URL (и при необходимости DEFAULT_MODEL).
Запуск из корня проекта: uv run python scripts/test_llm_client.py
"""

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


def main() -> None:
    print("=== Тест LLM-клиента ===\n")

    try:
        from app.config import get_settings
        from app.llm import structured_call
    except Exception as e:
        print(f"Импорт: {e}")
        sys.exit(1)

    s = get_settings()
    if not s.ai_provider_api_key:
        print("В .env не задан AI_PROVIDER_API_KEY. Добавьте ключ и перезапустите.")
        sys.exit(1)
    if not s.ai_provider_url:
        print("В .env не задан AI_PROVIDER_URL (например https://api.openai.com/v1).")
        sys.exit(1)

    model = s.agent_model("orchestrator")
    print(f"Модель (orchestrator): {model}")
    print("Отправляю простой запрос...\n")

    try:
        reply = structured_call(
            model=model,
            system="Ты помощник. Отвечай кратко, одним предложением.",
            user="Скажи привет и назови себя одним словом.",
        )
        print("Ответ LLM:")
        print(reply)
        print("\n--- OK: клиент отвечает ---")
    except Exception as e:
        print(f"Ошибка вызова LLM: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
