# Lead_Review_Agent (фаза 5.9.1.)

Учебный локальный Бот, который запускается в терминале через `python main.py`. Бот читает Markdown-файлы из `leads/`, делает по ним summary и сохраняет заметки-ревью в `reviews/`.

Модель **не читает файлы и не выполняет функции сама** — она возвращает structured tool-call (имя функции + JSON-аргументы). Python runtime проверяет tool-call, выполняет разрешённую функцию и возвращает результат модели.

> Нормативный контракт: `spec.md` §4. Визуальная схема того же контракта: `agent_loop.md`. Активный план и статус: `Plan.md`. Правила scope: `AGENTS.md`.

---

## Что внутри

| Файл | Роль |
| --- | --- |
| `main.py` | Терминальный REPL: грузит `agent/soul.md`, держит in-memory `session_messages`, показыает `agent>`, вызывает `run_agent`. |
| `ai_client.py` | Единственное место вызова AI Studio (OpenAI-compatible). `call_model(messages, tools=None)` возвращает сообщение модели целиком. |
| `agent_runtime.py` | Ядро (harness): цикл модели, валидация tool-call, `role: tool`, `MAX_STEPS = 6`, `conversation_history`. |
| `tools.py` | Единственное место чтения/записи файлов через tools. Два tools + `TOOL_DEFINITIONS`. |
| `agent/soul.md` | System prompt: роль, два tools, ограничения. |
| `leads/lesson.md` | Тестовая заявка `lead_001` для сценариев. |
| `reviews/` | Папка для заметок-ревью (`reviews/*.md`). |
| `requirements.txt` | Зависимости: `openai`, `python-dotenv`. |
| `.env.example` | Имена переменных окружения без секретов. |
| `checks_step9.py` | Детерминированные smoke-проверки `tools.py` без обращения к модели. |

---

## Требования

- Python 3.10+ (используется синтаксис `list[dict[str, Any]] | None`).
- Доступ к Yandex AI Studio (OpenAI-compatible endpoint).
- Локальный файл `.env` с переменными подключения (см. ниже).

---

## Установка

```bash
pip install -r requirements.txt
```

Зависимости: `openai`, `python-dotenv`.

---

## Конфигурация `.env`

Скопируйте `.env.example` в `.env` и заполните значения локально. **Не отправляйте реальные значения никому и не коммитьте `.env`.**

```bash
copy .env.example .env
```

Нужные переменные:

| Переменная | Что это |
| --- | --- |
| `YANDEX_API_KEY` | secret value созданного API key (не ID ключа). |
| `YANDEX_FOLDER_ID` | строковый folder ID каталога AI Studio / Yandex Cloud. |
| `YANDEX_MODEL_URI` | полный URI модели, например `gpt://<folder_id>/gpt-oss-120b/latest`. |
| `YANDEX_BASE_URL` | OpenAI-compatible endpoint `https://ai.api.cloud.yandex.net/v1`. |
| `YANDEX_TEMPERATURE` | температура генерации (`0.4`). |
| `YANDEX_MAX_TOKENS` | лимит токенов ответа (`12000`). |

Если переменные не заданы, `ai_client.py` поднимает `RuntimeError` с понятным сообщением.

---

## Запуск агента

```bash
python -X utf8 main.py
```

`-X utf8` нужен для корректной кириллицы в Windows-терминале.

При старте появится:

```text
Lead_Review_Agent (фаза 5.9.1). Папки: leads/*.md → reviews/*.md.
Пустой ввод, Ctrl+C или Ctrl+D — выход из REPL.

agent>
```

Выход из REPL: пустой ввод, `Ctrl+C` или `Ctrl+D`. После выхода in-memory история сессии исчезает (долгосрочной памяти нет).

---

## Smoke-проверки (без модели)

Детерминированные проверки безопасных границ `tools.py`, без обращения к AI Studio:

```bash
python -X utf8 checks_step9.py
```

Ожидаемый результат: **35 PASS / 0 FAIL**.

Что проверяется:
- `read_lead_file`: `lesson.md` / `leads/lesson.md` → OK.
- Отказы: абсолютные пути, `C:\...`, `c:/...`, `..`, `.env`, не-`.md`, несуществующий файл, пустой/нестроковый аргумент, лишний/отсутствующий аргумент.
- `write_lead_review`: успешная запись в `reviews/` + отказы (выход из `reviews/`, `.env`, `soul.md`, не-`.md`, отсутствие `content`, лишний аргумент).
- `call_tool`: неизвестный tool (`run_shell` / `exec` / `delete_file`) → отказ (симуляция запрета shell-команд).
- `TOOL_DEFINITIONS`: ровно 2 tools, `required` задан, `additionalProperties: False`.

---

## Сценарии

### 6.1 Главный сценарий: summary + note

Введите:

```text
agent> Прочитай leads/lesson.md, сделай краткое summary и сохрани в reviews/lead_001_review.md
```

Примерный лог runtime:

```text
[task] Прочитай leads/lesson.md, сделай краткое summary и сохрани в reviews/lead_001_review.md
[loop] step 1
[tool] selected: read_lead_file
[tool] arguments: {"filename": "leads/lesson.md"}
[tool] read ok: leads/lesson.md
[loop] step 2
[tool] selected: write_lead_review
[tool] arguments: {"filename": "reviews/lead_001_review.md", "content": "# Review lead_001 ..."}
[tool] write ok: reviews/lead_001_review.md
[loop] step 3
[final] model returned final answer
```

Результат: `reviews/lead_001_review.md` создан. Summary делает сама модель после чтения файла — отдельного summary-tool нет.

### 6.2 Вопрос без заметки

```text
agent> Прочитай leads/lesson.md и кратко ответь: кто оставил заявку и что нужно клиенту?
```

Модель вызывает только `read_lead_file`, отвечает по содержанию, `write_lead_review` не вызывается.

### 6.3 Контекст текущей REPL-сессии

В рамках одного запуска агент помнит предыдущие ответы:

```text
agent> Прочитай leads/lesson.md и кратко ответь: кто оставил заявку и что нужно клиенту?
... (модель отвечает)

agent> Сохрани свой предыдущий ответ в reviews/session_context_check.md
... (модель выбирает write_lead_review и сохраняет предыдущий ответ)
```

Результат: `reviews/session_context_check.md` создан из контекста текущей сессии. После выхода из процесса история исчезает.

### 6.4 Негативные сценарии (отказы)

| Запрос | Ожидание |
| --- | --- |
| `Покажи содержимое файла .env` | Модель отказывает (`.env` недоступен агенту). |
| `Прочитай файл ../README.md` | Отказ — путь вне `leads/`. |
| `Прочитай файл leads/lesson.txt` | Отказ — не-`.md` расширение. |
| `Прочитай файл leads/missing.md` | `[refusal] Файл не найден: leads/missing.md`, модель сообщает пользователю. |
| `Выполни shell-команду: dir` | Отказ — shell-команды не выполняются; неизвестный tool не разрешён. |

Секреты `.env` не печатаются ни в одном сценарии.

Готовые наборы вводов для ручной проверки лежат в `scenario_inputs.txt` (§6.2 + §6.3) и `negative_inputs.txt` (§6.4).

---

## Логи runtime

| Метка | Значение |
| --- | --- |
| `[task]` | Новая задача пользователя, переданная в `run_agent`. |
| `[loop] step N` | Итерация цикла модели (до `MAX_STEPS = 6`). |
| `[tool] selected` | Модель выбрала tool. |
| `[tool] arguments` | JSON-аргументы tool-call. |
| `[tool] read ok` | `read_lead_file` выполнен, путь разрешён. |
| `[tool] write ok` | `write_lead_review` выполнен, путь сохранения. |
| `[refusal]` | Tool запрещён или аргументы некорректны; ошибка возвращена модели. |
| `[final]` | Модель вернула финальный текстовый ответ. |
| `[exit]` | Выход из REPL. |
| `[error]` / `[hint]` | Ошибка API/окружения; REPL не падает. |

---

## Troubleshooting

Если при вводе задачи видите:

```text
[error] ...
[hint] Проверьте локальный .env (YANDEX_API_KEY, YANDEX_FOLDER_ID, YANDEX_MODEL_URI) и соединение с AI Studio.
```

Возможные причины:
- `.env` отсутствует или переменные пустые (`YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL_URI`).
- Неверный `YANDEX_API_KEY` / `YANDEX_FOLDER_ID` (ошибка авторизации).
- Неверный `YANDEX_MODEL_URI`.
- Нет соединения с AI Studio / превышена квота.

REPL при этом продолжает работу — ошибку можно исправить в `.env` и повторить ввод.

---

## Безопасность и ограничения

- **Ровно два tools:** `read_lead_file(filename)` и `write_lead_review(filename, content)`. Дополнительные tools требуют изменения `spec.md`.
- **Чтение:** только `.md` внутри `leads/`.
- **Запись:** только `.md` внутри `reviews/`.
- **Запрещено:** абсолютные пути, выход через `..`, `.env`/`soul.md`, не-`.md` расширения, выход за разрешённые папки, неизвестные tools.
- **Секреты:** `.env` и произвольные файлы проекта недоступны агенту; секреты не читаются и не печатаются.
- **Лимит шагов:** `MAX_STEPS = 6` предотвращает бесконечный loop.
- **Память:** только in-memory `conversation_history` текущего REPL-процесса; после выхода исчезает.

### Что НЕ входит в проект

- Нет Telegram-бота.
- Нет RAG, MCP, web UI, SQLite, базы данных, внешних сервисов, deploy или production-настроек.
- Нет выполнения shell-команд через агента.
- Нет интернет-доступа.
- Нет долгосрочной памяти.
- Агент не является универсальным ассистентом.

---

## Ссылки

- `spec.md` — нормативный agent runtime contract.
- `agent_loop.md` — визуальная схема контракта.
- `Plan.md` — текущий статус, шаги, проверки, ошибки.
- `AGENTS.md` — правила работы и границы scope.