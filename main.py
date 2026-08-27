"""main.py — терминальный REPL для Lead_Review_Agent (фаза 5.9.1).

Точка входа: ``python main.py``.

Загружает ``agent/soul.md`` как system prompt, создаёт in-memory историю
сессии (``session_messages``), принимает ввод пользователя в цикле и передаёт
задачу в ``run_agent``. После выхода из процесса история исчезает.
"""

from pathlib import Path
from typing import Any

from agent_runtime import run_agent


PROJECT_ROOT = Path(__file__).resolve().parent
SOUL_PATH = PROJECT_ROOT / "agent" / "soul.md"
PROMPT = "agent> "


def load_system_prompt() -> str:
    """Читает ``agent/soul.md`` — единственный system prompt агента."""
    if not SOUL_PATH.exists():
        raise SystemExit(
            f"System prompt не найден: {SOUL_PATH}. "
            "Создайте agent/soul.md по spec.md §3.5."
        )
    return SOUL_PATH.read_text(encoding="utf-8")


def main() -> None:
    system_prompt = load_system_prompt()
    session_messages: list[dict[str, Any]] = []

    print("Lead_Review_Agent (фаза 5.9.1). Папки: leads/*.md → reviews/*.md.")
    print("Пустой ввод, Ctrl+C или Ctrl+D — выход из REPL.\n")

    while True:
        try:
            user_input = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print("\n[exit] сессия завершена.")
            break

        task = user_input.strip()
        if not task:
            print("[exit] пустой ввод — выход из REPL.")
            break

        try:
            answer = run_agent(
                task,
                system_prompt,
                conversation_history=session_messages,
            )
        except Exception as exc:
            print(f"[error] {exc}")
            print(
                "[hint] Проверьте локальный .env "
                "(YANDEX_API_KEY, YANDEX_FOLDER_ID, YANDEX_MODEL_URI) "
                "и соединение с AI Studio."
            )
            continue

        print()
        print(answer)
        print()


if __name__ == "__main__":
    main()