"""CLI для ручной проверки модуля: python -m zulip_tool."""

import json
import sys


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Использование: python -m zulip_tool <команда> [аргументы]\n"
            "  streams              — список стримов\n"
            "  topics <stream>      — топики в стриме\n"
            "  search <query>       — поиск сообщений\n"
            "  topic <stream> <topic> — сообщения в топике\n"
            "  message <id>         — одно сообщение по id"
        )
        sys.exit(1)
    cmd = sys.argv[1].lower()
    try:
        from . import (
            get_message,
            get_stream,
            list_messages_in_topic,
            list_streams,
            list_topics,
            search_messages,
        )
    except Exception as e:
        print(f"Ошибка конфигурации: {e}", file=sys.stderr)
        print("Проверьте .env: ZULIP_SITE, ZULIP_EMAIL, ZULIP_API_KEY", file=sys.stderr)
        sys.exit(2)
    if cmd == "streams":
        streams = list_streams()
        for s in streams:
            print(f"  {s.id}: {s.name} — {s.description[:50] or '(нет описания)'}...")
        print(f"Всего: {len(streams)}")
    elif cmd == "topics" and len(sys.argv) >= 3:
        stream = sys.argv[2]
        topics = list_topics(stream)
        for t in topics:
            print(f"  {t.name} (max_id={t.max_message_id})")
        print(f"Всего: {len(topics)}")
    elif cmd == "search" and len(sys.argv) >= 3:
        query = " ".join(sys.argv[2:])
        messages = search_messages(query, limit=10)
        for m in messages:
            print(f"  [{m.stream_name}/{m.topic_name}] {m.sender_name}: {m.content[:80]}...")
            print(f"    {m.link}")
        print(f"Найдено: {len(messages)}")
    elif cmd == "topic" and len(sys.argv) >= 4:
        stream, topic = sys.argv[2], sys.argv[3]
        messages = list_messages_in_topic(stream, topic, limit=10)
        for m in messages:
            print(f"  {m.sender_name}: {m.content[:80]}...")
        print(f"Всего: {len(messages)}")
    elif cmd == "message" and len(sys.argv) >= 3:
        msg_id = int(sys.argv[2])
        m = get_message(msg_id)
        print(json.dumps({"id": m.id, "content": m.content, "sender": m.sender_name, "link": m.link}, ensure_ascii=False, indent=2))
    else:
        print("Неизвестная команда или не хватает аргументов.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
