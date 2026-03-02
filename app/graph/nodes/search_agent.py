"""
Узел поискового агента (pipeline_search_agent.md § 7).

Итеративный поиск: генерация запросов → отбор стримов → отбор топиков → сбор сообщений → оценка релевантности → curated_findings.
Соблюдаются лимиты MAX_LLM_CALLS_PER_RUN и MAX_ZULIP_CALLS_PER_RUN.
"""

import json
import re
from typing import Any

from zulip_tool import list_streams, list_messages_in_topic, list_topics
from zulip_tool.models import Message, Stream, Topic

from app.config import get_settings
from app.llm import structured_call
from app.prompts.search_agent import (
    MESSAGE_RELEVANCE_SYSTEM,
    MESSAGE_RELEVANCE_USER,
    SEARCH_QUERIES_SYSTEM,
    SEARCH_QUERIES_USER,
    STREAM_SELECTION_SYSTEM,
    STREAM_SELECTION_USER,
    TOPIC_SELECTION_SYSTEM,
    TOPIC_SELECTION_USER,
)
from app.schemas import AgentState
from app.schemas.agent_outputs import (
    CuratedFindings,
    JsonSnippet,
    MessageFinding,
    MessageRelevanceOutput,
    SearchQueriesOutput,
    StreamSelectionOutput,
    TopicSelectionOutput,
)


def _parse_json(text: str) -> dict[str, Any]:
    """Извлекает JSON из ответа LLM (убирает обёртку в ```json ... ``` при наличии)."""
    text = (text or "").strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def search_agent_node(state: AgentState) -> dict[str, Any]:
    """Пайплайн по pipeline_search_agent.md § 7: запросы → стримы → топики → сообщения → оценка → выход."""
    task = (state.get("search_task") or "").strip()
    user_input = (state.get("current_user_input") or "").strip()
    if not task:
        return {"curated_findings": CuratedFindings(summary="Задание пусто.").model_dump()}

    settings = get_settings()
    llm_calls = 0
    zulip_calls = 0

    def can_llm() -> bool:
        return llm_calls < settings.max_llm_calls_per_run

    def can_zulip() -> bool:
        return zulip_calls < settings.max_zulip_calls_per_run

    model = settings.agent_model("search_agent")
    task_description = task if not user_input else f"{task}\nВопрос: {user_input}"
    log = settings.log_search_agent

    # --- Шаг 1: генерация поисковых запросов ---
    if log:
        print("[search_agent] Шаг 1: генерация поисковых запросов (LLM)...")
    if not can_llm():
        return _empty_findings(task, "Достигнут лимит вызовов LLM до генерации запросов.")

    user_msg = SEARCH_QUERIES_USER.format(search_task=task, user_input=user_input or "(не указан)")
    raw = structured_call(model, SEARCH_QUERIES_SYSTEM, user_msg)
    llm_calls += 1
    try:
        data = _parse_json(raw)
        queries_out = SearchQueriesOutput.model_validate(data)
    except Exception:
        queries_out = SearchQueriesOutput(queries=[task])
    queries = queries_out.queries[: settings.max_search_queries]
    if not queries:
        queries = [task]
    if log:
        print(f"[search_agent] Запросы ({len(queries)}): {queries[:3]}{'...' if len(queries) > 3 else ''}")

    # --- Шаг 2: подбор стримов ---
    if log:
        print("[search_agent] Шаг 2: list_streams (Zulip)...")
    if not can_zulip():
        return _empty_findings(task, "Достигнут лимит вызовов Zulip до получения стримов.")

    streams: list[Stream] = list_streams()
    zulip_calls += 1

    if not streams:
        return _empty_findings(task, "Стримы не получены.")
    if log:
        print(f"[search_agent] Стримов получено: {len(streams)}")

    if not can_llm():
        return _empty_findings(task, "Достигнут лимит вызовов LLM до отбора стримов.")
    if log:
        print("[search_agent] Отбор стримов (LLM)...")
    streams_list = "\n".join(f"id={s.id}, name={s.name}, description={s.description or ''}" for s in streams)
    user_msg = STREAM_SELECTION_USER.format(
        task_description=task_description,
        streams_list=streams_list,
        max_streams=settings.max_streams_select,
    )
    raw = structured_call(model, STREAM_SELECTION_SYSTEM, user_msg)
    llm_calls += 1
    try:
        data = _parse_json(raw)
        sel = StreamSelectionOutput.model_validate(data)
    except Exception:
        sel = StreamSelectionOutput(stream_ids=[])
    stream_id_to_stream = {s.id: s for s in streams}
    stream_ids = [sid for sid in sel.stream_ids if any(s.id == sid for s in streams)][: settings.max_streams_select]
    if not stream_ids:
        stream_ids = [s.id for s in streams[: settings.max_streams_select]]
    if log:
        names = [stream_id_to_stream[sid].name for sid in stream_ids if sid in stream_id_to_stream]
        print(f"[search_agent] Выбрано стримов: {len(stream_ids)} — {names[:5]}{'...' if len(names) > 5 else ''}")

    # --- Шаг 3: подбор топиков по каждому стриму ---
    pairs: list[tuple[int, str]] = []  # (stream_id, topic_name)

    if log:
        print("[search_agent] Шаг 3: list_topics + отбор топиков по стримам (Zulip + LLM)...")
    for sid in stream_ids:
        if not can_zulip():
            break
        topics_list: list[Topic] = list_topics(sid)
        zulip_calls += 1
        if not topics_list:
            continue
        if not can_llm():
            break
        stream_name = stream_id_to_stream.get(sid)
        stream_name_str = stream_name.name if stream_name else str(sid)
        topics_list_str = ", ".join(t.name for t in topics_list)
        user_msg = TOPIC_SELECTION_USER.format(
            stream_name=stream_name_str,
            task_description=task_description,
            topics_list=topics_list_str,
            max_topics=settings.max_topics_per_stream,
        )
        raw = structured_call(model, TOPIC_SELECTION_SYSTEM, user_msg)
        llm_calls += 1
        try:
            data = _parse_json(raw)
            top_out = TopicSelectionOutput.model_validate(data)
        except Exception:
            top_out = TopicSelectionOutput(topics=[])
        topic_names = [t for t in top_out.topics if any(x.name == t for x in topics_list)][: settings.max_topics_per_stream]
        for tn in topic_names:
            pairs.append((sid, tn))
        if len(pairs) >= settings.max_topics_total:
            pairs = pairs[: settings.max_topics_total]
            break

    pairs = pairs[: settings.max_topics_total]
    if log:
        print(f"[search_agent] Пар (стрим, топик): {len(pairs)}")

    # --- Шаг 4: сбор сообщений по парам (stream, topic) ---
    if log:
        print("[search_agent] Шаг 4: list_messages_in_topic по парам (Zulip)...")
    all_messages: list[tuple[int, str, Message]] = []  # (stream_id, topic_name, message)
    for sid, tname in pairs:
        if not can_zulip():
            break
        msgs = list_messages_in_topic(sid, tname, limit=settings.max_messages_per_topic)
        zulip_calls += 1
        for m in msgs:
            all_messages.append((sid, tname, m))

    if log:
        print(f"[search_agent] Собрано сообщений: {len(all_messages)} (Zulip вызовов: {zulip_calls})")
    if not all_messages:
        return _empty_findings(task, "В выбранных стримах и топиках сообщений не найдено.")

    # --- Шаг 5: оценка релевантности (батчами) ---
    if log:
        print("[search_agent] Шаг 5: оценка релевантности сообщений (LLM, батчами)...")
    relevant_indices: set[int] = set()
    verdict = "no"
    summary = ""

    batch_size = settings.message_eval_batch_size
    for start in range(0, len(all_messages), batch_size):
        if not can_llm():
            break
        batch = all_messages[start : start + batch_size]
        # Индексы в батче локальные (0, 1, 2, ...), маппим на глобальные; элемент батча — (stream_id, topic_name, Message)
        messages_text = "\n".join(f"{i}: {(msg.content or '')[:400]}" for i, (_, _, msg) in enumerate(batch))
        user_msg = MESSAGE_RELEVANCE_USER.format(user_question=task_description, messages_text=messages_text)
        raw = structured_call(model, MESSAGE_RELEVANCE_SYSTEM, user_msg)
        llm_calls += 1
        try:
            data = _parse_json(raw)
            rel_out = MessageRelevanceOutput.model_validate(data)
        except Exception:
            rel_out = MessageRelevanceOutput(relevances=[], verdict="no", summary="")
        for r in rel_out.relevances:
            global_idx = start + r.index
            if r.relevant and 0 <= global_idx < len(all_messages):
                relevant_indices.add(global_idx)
        if rel_out.verdict and rel_out.verdict != "no":
            verdict = rel_out.verdict
        if rel_out.summary:
            summary = rel_out.summary
    if log:
        print(f"[search_agent] Релевантных сообщений: {len(relevant_indices)}, вердикт: {verdict} (LLM вызовов: {llm_calls})")

    if not summary:
        if relevant_indices:
            summary = "Найдены релевантные сообщения; ответ может быть частичным."
        else:
            summary = "В выбранных стримах и топиках ответа на вопрос не найдено."

    # --- Шаг 6: формирование curated_findings только из релевантных ---
    if log:
        print("[search_agent] Шаг 6: формирование curated_findings...")
    items: list[MessageFinding] = []
    json_snippets: list[dict[str, str]] = []

    for idx in sorted(relevant_indices):
        if idx >= len(all_messages):
            continue
        _, _, m = all_messages[idx]
        items.append(
            MessageFinding(
                content_snippet=(m.content or "")[:500],
                sender=m.sender_name,
                link=m.link,
                message_id=m.id,
            )
        )
        # Простое извлечение JSON-блоков из content (опционально)
        for snip in _extract_json_snippets(m.content):
            json_snippets.append(snip)

    findings = CuratedFindings(
        query_used=task,
        messages=items,
        json_snippets=[JsonSnippet(**s) for s in json_snippets],
        summary=summary,
        next_suggested_queries=[],
    )
    if log:
        print(f"[search_agent] Готово: {len(items)} сообщений в подборке, {len(json_snippets)} json_snippets")
    return {"curated_findings": findings.model_dump()}


def _empty_findings(query_used: str, summary: str) -> dict[str, Any]:
    return {
        "curated_findings": CuratedFindings(
            query_used=query_used,
            messages=[],
            json_snippets=[],
            summary=summary,
            next_suggested_queries=[],
        ).model_dump()
    }


def _extract_json_snippets(content: str | None) -> list[dict[str, str]]:
    """Вытаскивает фрагменты, похожие на JSON, из текста сообщения."""
    if not content:
        return []
    snippets: list[dict[str, str]] = []
    # Ищем блоки в ```json ... ``` или {...}
    for pattern in (r"```json\s*([\s\S]*?)```", r"```\s*([\s\S]*?)```", r"(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})"):
        for m in re.finditer(pattern, content):
            raw = (m.group(1) or "").strip()
            if raw.startswith("{") and len(raw) > 10:
                try:
                    json.loads(raw)
                    snippets.append({"content": raw[:2000], "source_url": "", "description": ""})
                except json.JSONDecodeError:
                    pass
    return snippets[:5]
