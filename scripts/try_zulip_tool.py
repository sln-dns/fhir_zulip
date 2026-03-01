#!/usr/bin/env python3
"""
Скрипт для проверки работы модуля zulip_tool.

Запуск из корня проекта (где лежит .env):
    uv run python scripts/try_zulip_tool.py
"""

import sys

from zulip_tool import (
    ZulipConfigError,
    get_stream,
    list_messages_in_topic,
    list_streams,
    list_topics,
    search_messages,
)


def main() -> None:
    print("=== Проверка zulip_tool ===\n")

    # 1. Список стримов
    try:
        streams = list_streams()
    except ZulipConfigError as e:
        print(f"Конфигурация: {e}")
        print("Проверьте .env: ZULIP_SITE, ZULIP_EMAIL, ZULIP_API_KEY")
        sys.exit(1)
    except Exception as e:
        print(f"Ошибка при list_streams(): {e}")
        sys.exit(1)

    print(f"Стримов получено: {len(streams)}\n")
    for s in streams[:10]:
        print(f"  [{s.id}] {s.name}")
        if s.description:
            print(f"      {s.description[:60]}...")
    if len(streams) > 10:
        print(f"  ... и ещё {len(streams) - 10}")

    # 2. Один стрим по имени (первый из списка)
    if streams:
        name = streams[0].name
        print(f"\n--- get_stream(name={name!r}) ---")
        try:
            stream = get_stream(name=name)
            print(f"  id={stream.id}, name={stream.name}, private={stream.is_private}")
        except Exception as e:
            print(f"  Ошибка: {e}")

    # 3. Топики в первом стриме
    if streams:
        stream_name = streams[0].name
        print(f"\n--- list_topics({stream_name!r}) ---")
        try:
            topics = list_topics(stream_name)
            print(f"  Топиков: {len(topics)}")
            for t in topics[:5]:
                print(f"    - {t.name} (max_id={t.max_message_id})")
            if len(topics) > 5:
                print(f"    ... и ещё {len(topics) - 5}")
        except Exception as e:
            print(f"  Ошибка: {e}")

    # 4. Поиск сообщений (короткий запрос)
    print("\n--- search_messages('FHIR', limit=3) ---")
    try:
        messages = search_messages("FHIR", limit=3)
        print(f"  Найдено: {len(messages)}")
        for m in messages:
            content_preview = (m.content or "")[:80].replace("\n", " ")
            print(f"  [{m.stream_name}/{m.topic_name}] {m.sender_name}: {content_preview}...")
            print(f"    {m.link}")
    except Exception as e:
        print(f"  Ошибка: {e}")

    # 5. Сообщения в топике (если есть стрим и топик)
    if streams:
        topics = list_topics(streams[0].name)
        if topics:
            topic_name = topics[0].name
            print(f"\n--- list_messages_in_topic({streams[0].name!r}, {topic_name!r}, limit=2) ---")
            try:
                msgs = list_messages_in_topic(streams[0].name, topic_name, limit=2)
                print(f"  Сообщений: {len(msgs)}")
                for m in msgs:
                    content_preview = (m.content or "")[:60].replace("\n", " ")
                    print(f"  {m.sender_name}: {content_preview}...")
            except Exception as e:
                print(f"  Ошибка: {e}")

    print("\n=== Готово ===")


if __name__ == "__main__":
    main()
