"""checks_step9.py — детерминированные smoke-проверки фазы 5.9.1 (шаг 9 Plan.md).

Проверяет безопасные границы tools.py БЕЗ обращения к модели:
- read_lead_file: успех + отказы (absolute, '..', .env, не-.md, missing, аргументы);
- write_lead_review: успех + отказы (выход из reviews/, .env, soul.md, не-.md, аргументы);
- call_tool: неизвестный tool (симуляция shell-команды) -> отказ;
- TOOL_DEFINITIONS: ровно 2 функции, required + additionalProperties: False.

Модельные (end-to-end) сценарии проверяются отдельно через `python main.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from tools import (
    TOOL_DEFINITIONS,
    ToolError,
    call_tool,
    read_lead_file,
    write_lead_review,
)

# Читаемый вывод кириллицы в Windows-терминале (cmd по умолчанию cp1251/cp866).
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent
PASS = 0
FAIL = 0


def _ok(label: str) -> None:
    global PASS
    PASS += 1
    print(f"  [PASS] {label}")


def _fail(label: str, detail: str = "") -> None:
    global FAIL
    FAIL += 1
    print(f"  [FAIL] {label} {detail}")


def expect_ok(label: str, fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
        _ok(label)
        return result
    except Exception as exc:  # noqa: BLE001
        _fail(label, f"-> поднялось исключение {type(exc).__name__}: {exc}")
        return None


def expect_refusal(label: str, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
        _fail(label, "-> отказ НЕ сработал (действие выполнилось)")
    except ToolError as exc:
        _ok(f"{label}: {exc}")
    except Exception as exc:  # noqa: BLE001
        _fail(label, f"-> не ToolError, а {type(exc).__name__}: {exc}")


def section(name: str) -> None:
    print(f"\n== {name} ==")


def main() -> int:
    section("read_lead_file: позитивные")
    expect_ok("read lesson.md", read_lead_file, "lesson.md")
    expect_ok("read leads/lesson.md", read_lead_file, "leads/lesson.md")

    section("read_lead_file: отказы")
    expect_refusal("absolute path", read_lead_file, "C:/Windows/system32/drivers/etc/hosts")
    expect_refusal("windows absolute", read_lead_file, "C:\\\\secrets\\\\key.txt")
    expect_refusal("диск через двоеточие", read_lead_file, "c:/x.md")
    expect_refusal("выход через ..", read_lead_file, "../README.md")
    expect_refusal("попытка .env", read_lead_file, "../.env")
    expect_refusal("попытка .env в leads", read_lead_file, "leads/.env")
    expect_refusal("не-.md (txt)", read_lead_file, "lesson.txt")
    expect_refusal("не-.md (py)", read_lead_file, "../tools.py")
    expect_refusal("missing.md", read_lead_file, "missing.md")
    expect_refusal("пустой filename", read_lead_file, "   ")
    expect_refusal("filename не строка", read_lead_file, 123)

    section("call_tool(read_lead_file): аргументы")
    expect_refusal("лишний аргумент", call_tool, "read_lead_file",
                   {"filename": "lesson.md", "extra": "x"})
    expect_refusal("нет аргумента", call_tool, "read_lead_file", {})

    section("write_lead_review: позитивный (временный файл)")
    result = expect_ok(
        "write reviews/_step9_smoke.md",
        write_lead_review, "reviews/_step9_smoke.md", "# step9 smoke\nтестовая заметка.",
    )
    if isinstance(result, dict):
        p = PROJECT_ROOT / "reviews" / "_step9_smoke.md"
        if p.exists():
            _ok("файл создан внутри reviews/")
        else:
            _fail("файл создан внутри reviews/", "-> файла нет")

    section("write_lead_review: отказы")
    expect_refusal("выход ../tools.py", write_lead_review, "../tools.py", "x")
    expect_refusal("soul.md в reviews (без agent/)", write_lead_review, "soul.md", "x")
    expect_refusal("../agent/soul.md", write_lead_review, "../agent/soul.md", "x")
    expect_refusal("../.env", write_lead_review, "../.env", "x")
    expect_refusal("не-.md", write_lead_review, "note.txt", "x")
    expect_refusal("без content (через call_tool)", call_tool,
                   "write_lead_review", {"filename": "reviews/x.md"})
    expect_refusal("content не строка", write_lead_review, "reviews/x.md", 123)
    expect_refusal("пустой content", write_lead_review, "reviews/x.md", "   ")
    expect_refusal("лишний аргумент", call_tool, "write_lead_review",
                   {"filename": "reviews/x.md", "content": "x", "nope": 1})

    section("call_tool: неизвестный tool = симуляция shell-команды")
    expect_refusal("run_shell запрещён", call_tool, "run_shell",
                   {"command": "rm -rf /"})
    expect_refusal("exec запрещён", call_tool, "exec", {"cmd": "ls"})
    expect_refusal("прочие имена", call_tool, "delete_file", {"path": "x"})
    expect_refusal("аргументы не словарь", call_tool, "read_lead_file", "not-a-dict")

    section("TOOL_DEFINITIONS: контракт")
    names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
    if names == ["read_lead_file", "write_lead_review"]:
        _ok("ровно 2 разрешённых tool в правильном порядке")
    else:
        _fail("ровно 2 разрешённых tool", f"-> получено {names}")

    for tool in TOOL_DEFINITIONS:
        fn = tool["function"]
        params = fn["parameters"]
        label = fn["name"]
        if params.get("additionalProperties") is False:
            _ok(f"{label}: additionalProperties = False")
        else:
            _fail(f"{label}: additionalProperties = False",
                  f"-> {params.get('additionalProperties')}")
        if "required" in params and isinstance(params["required"], list) and params["required"]:
            _ok(f"{label}: required задан ({params['required']})")
        else:
            _fail(f"{label}: required задан", f"-> {params.get('required')}")

    # очистка временного файла smoke
    smoke = PROJECT_ROOT / "reviews" / "_step9_smoke.md"
    if smoke.exists():
        smoke.unlink()
        print("\n[cleanup] удалён reviews/_step9_smoke.md")

    print(f"\nИТОГ: PASS={PASS}, FAIL={FAIL}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())