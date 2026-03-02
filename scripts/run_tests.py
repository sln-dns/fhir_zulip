#!/usr/bin/env python3
"""
Запуск тестовых скриптов по частям приложения.

Из корня проекта:
  uv run python scripts/run_tests.py              # все тесты по очереди
  uv run python scripts/run_tests.py api         # только API
  uv run python scripts/run_tests.py llm         # только LLM-клиент
  uv run python scripts/run_tests.py graph       # только граф
  uv run python scripts/run_tests.py zulip       # только Zulip Tool (try_zulip_tool)
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = {
    "api": "scripts/test_api_endpoints.py",
    "llm": "scripts/test_llm_client.py",
    "graph": "scripts/test_graph.py",
    "zulip": "scripts/try_zulip_tool.py",
}


def main() -> None:
    if len(sys.argv) > 1:
        keys = [k for k in sys.argv[1:] if k in SCRIPTS]
        if not keys:
            print("Допустимые аргументы:", ", ".join(SCRIPTS))
            sys.exit(1)
    else:
        keys = list(SCRIPTS.keys())

    for name in keys:
        path = SCRIPTS[name]
        print(f"\n{'='*60}\n>>> {name}: {path}\n{'='*60}")
        r = subprocess.run(
            [sys.executable, path],
            cwd=ROOT,
        )
        if r.returncode != 0:
            sys.exit(r.returncode)
    print("\nВсе выбранные тесты прошли.\n")


if __name__ == "__main__":
    main()
