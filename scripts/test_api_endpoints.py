#!/usr/bin/env python3
"""
Проверка эндпоинтов API (без запуска сервера — через TestClient).

Тестирует: GET /health, GET /streams (если настроен Zulip), GET /messages/search.
Запуск из корня проекта: uv run python scripts/test_api_endpoints.py
"""

import sys
from pathlib import Path

# Корень проекта (родитель scripts/) в путь для импорта app
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


def main() -> None:
    print("=== Тест эндпоинтов API ===\n")

    try:
        from fastapi.testclient import TestClient
        from app.main import app
    except Exception as e:
        print(f"Импорт: {e}")
        sys.exit(1)

    client = TestClient(app)

    # 1. Health — всегда без внешних зависимостей
    print("1. GET /health")
    r = client.get("/health")
    if r.status_code != 200:
        print(f"   Ошибка: {r.status_code} {r.json()}")
        sys.exit(1)
    print(f"   {r.json()}")
    print("   OK\n")

    # 2. Streams — требует Zulip (ZULIP_EMAIL, ZULIP_API_KEY, ZULIP_SITE)
    print("2. GET /streams")
    r = client.get("/streams")
    if r.status_code == 200:
        data = r.json()
        print(f"   Стримов: {len(data)}")
        if data:
            print(f"   Первый: id={data[0].get('id')}, name={data[0].get('name')}")
        print("   OK\n")
    elif r.status_code == 503:
        print("   Пропуск: конфиг Zulip не задан (503). Задайте ZULIP_EMAIL, ZULIP_API_KEY, ZULIP_SITE в .env.\n")
    else:
        print(f"   Код: {r.status_code}, тело: {r.text[:200]}\n")

    # 3. Search — тоже Zulip
    print("3. GET /messages/search?q=FHIR&limit=2")
    r = client.get("/messages/search", params={"q": "FHIR", "limit": 2})
    if r.status_code == 200:
        data = r.json()
        print(f"   Сообщений: {len(data)}")
        if data:
            print(f"   Первое: id={data[0].get('id')}, sender={data[0].get('sender_name')}")
        print("   OK\n")
    elif r.status_code == 503:
        print("   Пропуск: конфиг Zulip не задан (503).\n")
    else:
        print(f"   Код: {r.status_code}\n")

    # 4. OpenAPI
    print("4. GET /openapi.json")
    r = client.get("/openapi.json")
    if r.status_code != 200:
        print(f"   Ошибка: {r.status_code}")
        sys.exit(1)
    spec = r.json()
    print(f"   Путей в спецификации: {len(spec.get('paths', {}))}")
    print("   OK\n")

    print("=== Основные эндпоинты отвечают ===\n")


if __name__ == "__main__":
    main()
