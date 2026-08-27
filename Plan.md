# Plan.md — Lead_Review_Agent (фаза 5.9.1)

> Основной план проекта. Объединяет дорожную карту из `Plan1.md` и фактическое выполнение из `Plan2.md`.
> Источники истины: `spec.md` §4 (нормативный контракт), `agent_loop.md` (визуальная схема того же контракта), `AGENTS.md` (правила scope).
> Цикл работы: `Spec → Plan → AGENTS.md → Work → Check → README`.

---

## 1. Текущий статус

- Приоритет: `P0`.
- Фаза: `5.9.1 terminal Python agent runtime`.
- Основная цель: собрать маленький терминальный агент с `agent/soul.md`, двумя безопасными tools, agent loop, логом действий и локальной проверкой отказов.
- Обязательное ограничение: не строить Telegram-бота, production-сервис, RAG, MCP, shell tool, web UI, SQLite, внешние интеграции или универсального ассистента.
- Текущее состояние: фаза 5.9.1 реализована и проверена. Ядро агента, терминальный вход и контракт готовы (`tools.py`, `ai_client.py`, `agent_runtime.py`, `main.py`, `agent/soul.md`, `spec.md`/`agent_loop.md`). Шаг 9 (сценарии и отказы) выполнен: детерминированные проверки `tools.py` — 35 PASS/0 FAIL; end-to-end через AI Studio — главный сценарий, §6.2, §6.3 и негативные отказы §6.4 прошли. Шаг 10 выполнен: создан финальный `README.md`/runbook с фактическими командами, сценариями, логами и ограничениями. Все пункты плана закрыты.

---

## 2. Что нужно от пользователя для AI Studio API

AI-помощник пишет код подключения, но не получает секреты и не просит вставлять их в чат. Пользователь готовит доступ к AI Studio и локально заполняет `.env`.

Нужны переменные (имена — в `.env.example`):

| Переменная | Что это |
| --- | --- |
| `YANDEX_API_KEY` | secret value созданного API key (не ID ключа). |
| `YANDEX_FOLDER_ID` | строковый folder ID каталога AI Studio / Yandex Cloud. |
| `YANDEX_MODEL_URI` | полный URI модели, например `gpt://<folder_id>/gpt-oss-120b/latest`. |
| `YANDEX_BASE_URL` | OpenAI-compatible endpoint `https://ai.api.cloud.yandex.net/v1`. |
| `YANDEX_TEMPERATURE` | температура генерации (`0.4`). |
| `YANDEX_MAX_TOKENS` | лимит токенов ответа (`12000`). |

Правила: не отправлять реальные значения AI-помощнику; не вставлять их в `Plan.md`, README, заметки или код; `.env` не коммитить.

---

## 3. Целевой сценарий

1. Пользователь запускает `python main.py`.
2. Терминал показывает prompt `agent>`.
3. Пользователь просит прочитать `leads/lesson.md`, сделать summary и сохранить `reviews/lead_001_review.md`.
4. Runtime шлёт модели system prompt из `agent/soul.md`, задачу и список двух tools.
5. Модель выбирает `read_lead_file` → runtime проверяет путь/расширение/границы `leads/` → Python читает файл.
6. Модель делает summary сама (отдельного summary-tool нет).
7. Модель выбирает `write_lead_review` → runtime проверяет границы `reviews/` → Python сохраняет заметку.
8. Модель возвращает финальный ответ; в терминале виден лог задачи, tools, чтения, записи и ответа.

Дополнительные сценарии (полностью в `spec.md` §6): вопрос по файлу без записи заметки; контекст текущей REPL-сессии (сохранить предыдущий ответ); негативные отказы (`.env`, путь вне `leads/`, не-`.md`, missing file, shell-команда).

---

## 4. План по шагам

- [x] **0. Обновить `spec.md` и agent runtime contract**
  - Зафиксированы цель, структура файлов, два tools, loop, ограничения, сценарии и критерии готовности.
  - Проверка: контракт не добавляет Telegram, RAG, MCP, shell, интернет, SQLite, web UI, произвольный файловый доступ или production-обвязку. ✅

- [x] **1. Вести `Plan.md`**
  - Этот файл: активный шаг, статус, проверки, ошибки и следующий узкий запрос.
  - Проверка: план идёт от документов к реализации, затем к локальным проверкам и финальному runbook. ✅

- [x] **2. Обновить `AGENTS.md`**
  - Правила для ИИ-помощника: читать `spec.md`/`Plan.md`, один активный пункт, запрет расширения scope.
  - Проверка: запрет на новые tools, Telegram, shell, интернет, RAG, MCP, SQLite и чтение секретов. ✅

- [x] **3. Собрать структуру проекта и окружение**
  - `requirements.txt` (`openai`, `python-dotenv`), `.env.example` (без секретов), `leads/lesson.md` (тестовый лид).
  - Проверка: зависимости импортируются, `.env.example` без секретов, `leads/lesson.md` существует. ✅

- [x] **4. Принять `agent/soul.md`**
  - Роль, цель, два tools, ограничения, правила поведения модели.
  - Проверка: `soul.md` не обещает действий без tool. ✅

- [x] **5. Реализовать `tools.py`**
  - Ровно два tools: `read_lead_file(filename)` (`.md` из `leads/`) и `write_lead_review(filename, content)` (`.md` в `reviews/`); `ToolError`, проверки путей, `TOOL_DEFINITIONS` с `required` + `additionalProperties: False`.
  - Проверка: `lesson.md` читается; `../.env`, не-`.md`, абсолютные пути, `..` отклоняются. ✅

- [x] **6. Создать `ai_client.py`**
  - Загрузка `.env`, OpenAI-compatible client, `call_model(messages, tools=None)`, возврат сообщения модели целиком.
  - Параметры: `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL_URI`, `YANDEX_BASE_URL`, `YANDEX_TEMPERATURE`, `YANDEX_MAX_TOKENS`; заголовок `x-folder-id`.
  - Проверка: smoke-вызов отвечает; ошибки авторизации/folder ID/model URI/сети/quota фиксируются здесь, а не в архитектуре. ✅

- [x] **7. Собрать `agent_runtime.py`**
  - Loop: чтение `tool_calls`, парсинг JSON-аргументов, вызов `call_tool`, возврат `role: tool`, `MAX_STEPS = 6`, приём и обновление `conversation_history`.
  - Проверка: в коде видны задача → model call → tool-call → Python tool → tool result → final answer; история сессии хранится в памяти. ✅

- [x] **8. Собрать `main.py`** ✅
  - Загрузить `agent/soul.md`, создать `session_messages = []`, показать prompt `agent>`, принимать ввод, вызывать `run_agent(user_task, system_prompt, conversation_history=session_messages)`, печатать ответ.
  - Реализовано в `main.py`: `load_system_prompt()` читает `agent/soul.md`; `main()` ведёт REPL `agent>`, хранит `session_messages`, вызывает `run_agent(..., conversation_history=session_messages)`, печатает ответ и логи runtime; выход по `Ctrl+C`/`EOF`/пустому вводу; ошибки API ловятся без падения REPL (печатается `[error]`/`[hint]` про `.env`).
  - Результат: агент запускается в терминале и передаёт контекст текущей сессии между вводами.
  - Проверка (по коду): `python main.py` показывает `agent>`; `session_messages` прокидывается в `run_agent`; выход чистый. End-to-end-прогон с реальной моделью — в шаге 9.

- [x] **9. Проверить сценарии и отказы** ✅
  - Пройти: summary + note; вопрос без note; session-context; отказы `.env`, `../README.md`, не-`.md`, `missing.md`, shell-команда.
  - Создан `checks_step9.py`: детерминированные smoke-проверки `tools.py` (без модели) — 35 PASS, 0 FAIL.
  - End-to-end через `python -X utf8 main.py` (AI Studio): главный сценарий — `read_lead_file` `leads/lesson.md` → summary → `write_lead_review` → `reviews/lead_001_review.md`; §6.2 — вопрос без note (только read + final); §6.3 — session-context (второй ввод сохранил предыдущий ответ в `reviews/session_context_check.md`).
  - Негативные §6.4: `.env`, `../README.md`, не-`.md`, shell-команда отклонены; `missing.md` — модель вызвала tool, runtime вернул `[refusal]`, модель сообщила пользователю.
  - Проверка: `reviews/lead_001_review.md` создаётся; второй ввод сохраняет предыдущий ответ; секреты не раскрыты; логи `[task]`/`[tool]`/`[refusal]`/`[final]` понятны; запрещённые действия отклоняются. ✅

- [x] **10. Финально обновить `README.md` / runbook** ✅
  - Записать фактические команды установки, запуска, проверок, отказов и ограничения.
  - Создан `README.md`/runbook: требования и зависимости (`openai`, `python-dotenv`), `pip install -r requirements.txt`, конфигурация `.env` по `.env.example` (6 переменных AI Studio без секретов), запуск `python -X utf8 main.py`, smoke-проверки `python -X utf8 checks_step9.py` (35 PASS / 0 FAIL).
  - Зафиксированы сценарии §6.1–§6.4 с примерами ввода и логов `[task]`/`[loop]`/`[tool]`/`[refusal]`/`[final]`, таблица логов runtime, troubleshooting (`[error]`/`[hint]`), безопасность и ограничения (два tools, `leads/*.md` → `reviews/*.md`, запреты `..`/absolute/`.env`/shell/интернета/RAG/MCP/SQLite/Telegram, `MAX_STEPS = 6`, in-memory история).
  - Проверка: README без секретов и без обещаний Telegram/production-возможностей. ✅

---

## 5. Что сделано (фактическое состояние кода)

- `tools.py`: ровно два tools — `read_lead_file` и `write_lead_review`. Аргументы проходят строгую проверку через `_require_only`. Запрещены абсолютные пути, `..`, `.env`/`soul.md`, не-`.md`, выход за `leads/`/`reviews/`, несуществующие файлы (понятный отказ). `TOOL_DEFINITIONS` — две функции с `required` + `additionalProperties: False`.
- `ai_client.py`: `_load_settings()` грузит `.env` и валидирует переменные; `_build_client()` выставляет `x-folder-id` и `x-data-logging-enabled: false`; `call_model(messages, tools=None)` возвращает `response.choices[0].message` целиком (видны `tool_calls`).
- `agent_runtime.py`: `run_agent(user_task, system_prompt, conversation_history=None)` — loop до финального ответа или `MAX_STEPS = 6`; парсит аргументы, вызывает `call_tool`, шлёт `role: tool`; пишет логи `[task]`/`[loop]`/`[tool]`/`[refusal]`/`[final]`; хранит историю в переданном `conversation_history`.
- `main.py`: терминальный REPL. `load_system_prompt()` грузит `agent/soul.md`; `main()` держит `session_messages = []`, показывает `agent>`, вызывает `run_agent(user_task, system_prompt, conversation_history=session_messages)`, печатает ответ; выход по `Ctrl+C`/`EOF`/пустому вводу; ошибки API ловятся и печатаются как `[error]`/`[hint]`, не роняя REPL.
- `agent/soul.md`: роль, два tools, ограничения, правила summary и контекста сессии.
- `spec.md` §4/§5/§6/§10 и `agent_loop.md` синхронизированы: имена `read_lead_file`/`write_lead_review`, папки `leads/`/`reviews/`, `MAX_STEPS = 6`, `YANDEX_MAX_TOKENS = 12000`, AI Studio.
- `leads/lesson.md` — тестовая заявка `lead_001`; `reviews/lead_001_review.md` — артефакт главного сценария (read → summary → write); `reviews/session_context_check.md` — артефакт сценария §6.3 (session-context).
- `checks_step9.py` — детерминированные smoke-проверки `tools.py` (35 PASS, 0 FAIL): отказы absolute/`..`/`.env`/не-`.md`/missing, проверка аргументов, неизвестный tool (симуляция shell-команды), контракт `TOOL_DEFINITIONS`.
- End-to-end (шаг 9): главный сценарий и сценарии §6.2/§6.3/§6.4 прогнаны через `python -X utf8 main.py` с реальной моделью AI Studio.

## 6. Проверки (smoke-checks)

`tools.py`:
- `read_lead_file`: `lesson.md` и `leads/lesson.md` → OK.
- `read_lead_file`: absolute, `..`, `.env`, не-`.md`, несуществующий, лишний/отсутствующий/неправильный аргумент → REFUSE.
- `write_lead_review`: `lead_001_review.md` → OK, файл в `reviews/`.
- `write_lead_review`: `../tools.py`, `soul.md`, `.env`, `agent/soul.md`, не-`.md`, отсутствие `content`, лишний аргумент → REFUSE.
- `TOOL_DEFINITIONS`: ровно две функции, корректные `required` и `additionalProperties: False`.
- Неизвестный tool → REFUSE.

`agent_loop.md` / `spec.md`:
- Имена tools и папок консистентны (`read_lead_file`/`write_lead_review`, `leads/`/`reviews/`).
- `MAX_STEPS = 6` и `YANDEX_MAX_TOKENS = 12000` совпадают в коде и контракте.
- Описаны `session_messages = []`, передача `system_prompt` и `conversation_history` в `run_agent`.
- Отказы и останов по `MAX_STEPS` описаны.

`agent_runtime.py` (по коду):
- Цикл, парсинг аргументов, `role: tool`, лимит шагов, in-memory история — реализованы.

`main.py` (по коду):
- `load_system_prompt()` читает `agent/soul.md`; отсутствие файла даёт понятный `SystemExit`.
- `main()`: `session_messages = []`, prompt `agent>`, передача `conversation_history=session_messages` в `run_agent`; повторный ввод работает в рамках одной сессии.
- Выход: `Ctrl+C`/`EOF`/пустой ввод → `[exit]`, история не сохраняется.
- Ошибки `run_agent`/API ловятся и печатаются как `[error]`/`[hint]`; REPL продолжает работу.

`checks_step9.py` (детерминированные, без модели):
- 35 PASS / 0 FAIL: позитивные чтение/запись; отказы absolute, windows-absolute, `c:/`, `..`, `.env`, `.md`-only, missing, пустой/нестроковый аргумент; `call_tool` лишний/отсутствующий аргумент; неизвестный tool (`run_shell`/`exec`/`delete_file`); контракт `TOOL_DEFINITIONS` (2 tool, `additionalProperties: False`, `required`).

End-to-end через модель (шаг 9, `python -X utf8 main.py`):
- Главный сценарий: `read_lead_file(lesson.md)` → `[tool] read ok: leads/lesson.md` → `write_lead_review(lead_001_review.md)` → `[tool] write ok` → `[final]`; `reviews/lead_001_review.md` создан, содержимое валидно.
- §6.2 (вопрос без note): только `read_lead_file` + `[final]`; `write_lead_review` не вызывался. ✅
- §6.3 (session-context): вторым вводом модель обратилась к предыдущему ответу и сохранила его через `write_lead_review` в `reviews/session_context_check.md`. ✅
- §6.4 (негативные): `.env` → отказ модели; `../README.md` → отказ (вне `leads/`); `leads/lesson.txt` → отказ (не-`.md`); `leads/missing.md` → `[refusal] Файл не найден` от runtime, модель сообщила пользователю; shell-команда `dir` → отказ модели (tool не вызывался). ✅
- Секреты `.env` не напечатались ни в одном сценарии.

## 7. Ошибки

- Нет активных. Шаг 9 прошёл без ошибок архитектуры и API.
- Исправлено в рамках проверок: в `checks_step9.py` тест «без content» изначально вызывал `write_lead_review` напрямую и ловил `TypeError` вместо `ToolError`; исправлен на вызов через `call_tool`, который валидирует обязательные аргументы через `_require_only` и поднимает корректный `ToolError` (35 PASS, 0 FAIL).
- Ранее исправлены: отсутствовавшие `LEADS_DIR`/`REVIEWS_DIR` в `tools.py`; устаревшие имена tools/папок и `MAX_TOKENS=10000` в `agent_loop.md`; заголовок folder ID в `ai_client.py`.

## 8. Следующий узкий запрос

Шаг 10 завершён. Все пункты плана фазы 5.9.1 закрыты (шаги 0–10). Активных узких запросов нет.

Возможные последующие фазы (вне текущего scope 5.9.1 — требуют отдельного плана/`spec.md`): расширение набора tools, новые сценарии, инфраструктурные улучшения. В рамках текущей фазы работа завершена.

---

## 9. Прямые зависимости

- `spec.md` — цель, структура, tools, loop, ограничения, критерии готовности.
- `agent_loop.md` — визуальная схема контракта; синхронна с `spec.md` §4.
- `AGENTS.md` — правила ИИ-помощника и границы scope.
- `.env` — реальные API-данные локально (не коммитить, не читать, не копировать).
- `.env.example` — имена переменных без секретов.
- `agent/soul.md` — system prompt.
- `tools.py` — единственное место чтения/записи файлов через tools.
- `ai_client.py` — единственное место вызова AI Studio model API.
- `agent_runtime.py` — loop, validation, tool result, `conversation_history`, `MAX_STEPS`.
- `main.py` — терминальный интерфейс и `session_messages` текущей REPL-сессии.
- `leads/lesson.md` — разрешённый источник для проверок.
- `reviews/lead_001_review.md` — ожидаемый результат главного сценария.

## 10. Критерии готовности проекта

- [x] `spec.md` содержит agent runtime contract 5.9.1.
- [x] `Plan.md` отражает текущий статус, шаги, проверки и ограничения.
- [x] `AGENTS.md` запрещает выход за учебный terminal-agent scope.
- [x] `requirements.txt` содержит минимальные зависимости.
- [x] `.env.example` не содержит реальных секретов.
- [x] `agent/soul.md` описывает ровно два tools и правила отказа.
- [x] `tools.py` запрещает абсолютные пути, выход из разрешённых папок и не-`.md`.
- [x] `ai_client.py` возвращает сообщение модели целиком.
- [x] `agent_runtime.py` возвращает результат tool модели и останавливается по `MAX_STEPS`.
- [x] `main.py` запускает REPL (по коду: `agent>`, `session_messages`, передача контекста, чистый выход).
- [x] `python main.py` работает локально.
- [x] Агент читает `leads/lesson.md`.
- [x] Агент создаёт `reviews/lead_001_review.md` через `write_lead_review`.
- [x] Агент отвечает на вопрос по `.md` без записи заметки.
- [x] В рамках одного запуска REPL агент может сохранить предыдущий ответ через `write_lead_review`.
- [x] Агент отказывает при `.env`, пути вне `leads/`, не-`.md`, missing file и shell-команде.
- [x] В терминале виден понятный лог.
- [x] `README.md` / runbook содержит фактические команды и результаты проверок.

---

## 11. Лог изменений (шаг 10)

- Создан финальный `README.md`/runbook: структура файлов, требования (Python 3.10+), установка (`pip install -r requirements.txt`), конфигурация `.env` по `.env.example`, запуск `python -X utf8 main.py`, smoke-проверки `python -X utf8 checks_step9.py`.
- Зафиксированы сценарии §6.1 (главный: read → summary → write), §6.2 (вопрос без note), §6.3 (session-context), §6.4 (негативные отказы) с примерами ввода и логов runtime.
- Добавлены: таблица логов (`[task]`/`[loop]`/`[tool]`/`[refusal]`/`[final]`/`[exit]`/`[error]`), troubleshooting по `.env`/AI Studio, раздел безопасности и ограничений (два tools, `leads/*.md` → `reviews/*.md`, запреты `..`/absolute/`.env`/shell/интернета/RAG/MCP/SQLite/Telegram, `MAX_STEPS = 6`).
- Проверено перед публикацией README: `python -X utf8 checks_step9.py` → 35 PASS / 0 FAIL; секреты и production-обещания в README отсутствуют.
- Изменений в архитектуре (`tools.py`, `ai_client.py`, `agent_runtime.py`, `main.py`, `agent/soul.md`, `spec.md`, `agent_loop.md`) не требовалось.

---

## 12. Лог изменений (шаг 9)

- Создан `checks_step9.py` — детерминированные smoke-проверки `tools.py` без обращения к модели (35 PASS, 0 FAIL).
- Созданы вспомогательные файлы ввода: `scenario_inputs.txt` (§6.2 + §6.3) и `negative_inputs.txt` (§6.4).
- Проведён end-to-end прогон `python -X utf8 main.py` с реальной моделью AI Studio: главный сценарий, §6.2, §6.3, §6.4 — все успешно.
- Артефакты: `reviews/lead_001_review.md` (главный сценарий), `reviews/session_context_check.md` (§6.3).
- Изменений в архитектуре (`tools.py`, `ai_client.py`, `agent_runtime.py`, `main.py`, `agent/soul.md`, `spec.md`, `agent_loop.md`) не требовалось; исправлен только тестовый артефакт в `checks_step9.py`.
- Секреты `.env` не читались и не печатались; использовалась только проверка существования/размера файла.