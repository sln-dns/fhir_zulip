#!/usr/bin/env python3
"""
Проверка графа LangGraph: один прогон с тестовым сообщением.

Требует: AI_PROVIDER_* в .env. При need_search=true потребуется Zulip (поисковый агент).
Запуск из корня проекта: uv run python scripts/test_graph.py [сообщение]
По умолчанию сообщение: "Привет" (поиск не нужен, ответ сразу от оркестратора).
"""

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


def main() -> None:
    message = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Привет"
    print("=== Тест графа (оркестратор → при необходимости поиск → проверка → ответ) ===\n")
    print(f"Сообщение: {message!r}\n")

    try:
        from app.graph import build_graph
        from app.config import get_settings
    except Exception as e:
        print(f"Импорт: {e}")
        sys.exit(1)

    s = get_settings()
    if not s.ai_provider_api_key:
        print("В .env не задан AI_PROVIDER_API_KEY.")
        sys.exit(1)

    graph = build_graph()
    initial = {
        "current_user_input": message,
        "messages": [],
        "search_check_cycle": 0,
    }
    config = {"configurable": {"thread_id": "test-script"}}

    print("Запуск графа...")
    try:
        result = graph.invoke(initial, config=config)
    except Exception as e:
        print(f"Ошибка графа: {e}")
        sys.exit(1)

    print("\n--- State после прогона ---")
    print("need_search:", result.get("need_search"))
    print("search_task:", (result.get("search_task") or "")[:80])
    print("curated_findings:", "есть" if result.get("curated_findings") else "нет")
    print("checker_result:", "есть" if result.get("checker_result") else "нет")

    fr = result.get("final_response")
    if fr:
        print("\n--- Финальный ответ ---")
        print("answer:", (fr.get("answer") or "")[:500])
        print("sources:", len(fr.get("sources") or []))
        print("caveat:", (fr.get("caveat") or "")[:200])
        print("\n--- OK: граф вернул final_response ---")
    else:
        print("\n--- final_response отсутствует (проверьте логику узлов) ---")
        sys.exit(1)


if __name__ == "__main__":
    main()
