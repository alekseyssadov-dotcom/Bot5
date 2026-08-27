# Agent Runtime

Визуальная схема и краткое описание agent runtime contract фазы `5.9.1`. Нормативный текстовый контракт lives в `spec.md` §4; этот файл и `spec.md` описывают один и тот же runtime и должны оставаться синхронизированными.

Архитектура агента на базе Yandex AI Studio (`gpt-oss-120b`) с поддержкой tools (function calling) и терминальным интерфейсом.

---

## Схема работы

```mermaid
flowchart LR
    classDef llm fill:#fff3e0,stroke:#fb8c00,color:#ef8200,stroke-width:2px;
    classDef agent fill:#dff7ec,stroke:#00a36c,color:#007a52,stroke-width:2px;
    classDef harness fill:#dcecff,stroke:#1f77d0,color:#1f66b1,stroke-width:2px;
    classDef env fill:#f2ddff,stroke:#a83bd7,color:#8f2bb8,stroke-width:2px;
    classDef tool fill:#e9f7ef,stroke:#00a36c,color:#007a52,stroke-width:2px;
    classDef error fill:#ffe7e7,stroke:#d34a4a,color:#b3261e,stroke-width:2px;
    classDef done fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20,stroke-width:2px;

    subgraph Interface["Терминальный интерфейс (main.py)"]
        direction TB
        A["Пользователь вводит задачу в терминале (prompt `agent>`)"]:::env
        K["Финальный ответ пользователю"]:::done
    end

    subgraph Runtime["Agent runtime (agent_runtime.py)"]
        direction TB
        B["main.py передаёт задачу и session_messages в agent_runtime.py"]:::harness
        C["Runtime отправляет модели system prompt, задачу и список tools"]:::harness
        F["Runtime проверяет имя tool, JSON-аргументы, путь, расширение и границы папок"]:::harness
        G{"Tool разрешён и аргументы безопасны?"}:::harness
        H["Runtime возвращает модели ошибку tool (role: tool)"]:::error
        J["Runtime возвращает результат tool модели (role: tool)"]:::harness
        L["MAX_STEPS превышен?"]:::harness
    end

    subgraph Model["Модель (Yandex AI Studio)"]
        direction TB
        D{"Модель выбрала tool?"}:::agent
        E["Модель возвращает финальный ответ"]:::llm
    end

    subgraph Python["Python tools (tools.py)"]
        direction TB
        I["Python выполняет разрешённый tool: read_lead_file / write_lead_review"]:::tool
    end

    A --> B --> C --> D
    D -- "Нет" --> E --> K
    D -- "Да" --> F --> G
    G -- "Нет" --> H --> C
    G -- "Да" --> I --> J --> L
    L -- "Нет" --> C
    L -- "Да (лимит)" --> K

    style Interface fill:#fbf4ff,stroke:#a83bd7,stroke-width:2px
    style Runtime fill:#f7fbff,stroke:#1f77d0,stroke-width:2px
    style Model fill:#fffaf2,stroke:#fb8c00,stroke-width:2px
    style Python fill:#f3fff8,stroke:#00a36c,stroke-width:2px
```

---

## Компоненты

### `main.py` — точка входа и терминальный интерфейс

- Читает `agent/soul.md` и использует его как `system_prompt`.
- Создаёт `session_messages = []` — in-memory историю текущего REPL-процесса.
- Показывает prompt `agent>`, принимает ввод пользователя.
- Передаёт `system_prompt` и `conversation_history=session_messages` в `run_agent(user_task, system_prompt, conversation_history=session_messages)`.
- Печатает ответ модели и передаёт контекст текущей сессии между вводами.
- После выхода из `python main.py` история исчезает (долгосрочной памяти нет).

### `agent_runtime.py` — ядро агента (harness)

Получает `system_prompt` параметром и отвечает за цикл взаимодействия с моделью:

1. Формирует запрос к модели: **system prompt + задача пользователя + список доступных tools**.
2. Получает ответ модели и проверяет, выбран ли tool.
3. Если tool выбран — **валидирует имя и аргументы** (разрешён ли tool, JSON-объект аргументов, полнота обязательных аргументов, отсутствие лишних, путь, расширение `.md`, границы папок `leads/` и `reviews/`).
4. Если модель просит неизвестный tool — **отказывает** и возвращает ошибку через `role: tool`.
5. Если модель вернула аргументы не JSON-объектом, пропустила обязательный аргумент или добавила лишний — runtime возвращает `ok`/`error` через `role: tool`.
6. Выполняет разрешённый tool в Python через `call_tool` из `tools.py` и возвращает результат модели через сообщение с `role: tool`.
7. Если tool запрещён или аргументы некорректны — возвращает модели **ошибку**, чтобы она могла скорректировать вызов.
8. Хранит в `conversation_history`: user messages, assistant messages, assistant message с `tool_calls` и tool results — до выхода из `python main.py`.
9. Повторяет цикл, пока модель не вернёт финальный текстовый ответ.
10. Останавливается по финальному ответу или по `MAX_STEPS = 6`, чтобы loop не стал бесконечным.
11. Принимает и обновляет `conversation_history` текущей REPL-сессии.
12. Терминальный вывод показывает выбранный tool, разрешённый путь, место сохранения review или отказ; секреты не печатаются.

### Модель (Yandex AI Studio)

- Модель `gpt-oss-120b` через Yandex AI Studio API (OpenAI-compatible endpoint).
- Принимает сообщения, system prompt и спецификацию tools.
- В каждой итерации решает: **вызвать tool** или **дать финальный ответ**.
- Вызывается только из `ai_client.py` через `call_model(messages, tools=None)`.

### Python tools (`tools.py`)

Разрешены ровно два tools. Дополнительные tools требуют отдельного изменения `spec.md`.

- `read_lead_file(filename)` — читает только `.md` внутри `leads/`.
- `write_lead_review(filename, content)` — пишет только `.md` внутри `reviews/`.
- Summary делает модель после чтения файла; отдельного summary-tool нет.
- Каждый tool имеет JSON-схему аргументов в `TOOL_DEFINITIONS` (`required` + `additionalProperties: False`).
- Выполняются только после проверки runtime'ом.
- Запрещают абсолютные пути, выход через `..`, не-`.md` расширения, `.env`/`soul.md` и выход за разрешённые папки.

---

## Конфигурация

Параметры подключения к Yandex AI Studio задаются через переменные окружения (`.env`). Секреты не коммитить, не читать в коде напрямую и не печатать.

| Переменная             | Описание                                  | Пример                                                  |
| ---------------------- | ----------------------------------------- | ------------------------------------------------------- |
| `YANDEX_API_KEY`       | API-ключ (secret value)                   | `<secret_key>`                                          |
| `YANDEX_FOLDER_ID`     | Идентификатор каталога (folder ID)        | `<folder_id>`                                           |
| `YANDEX_MODEL_URI`     | URI модели                                | `gpt://<folder_id>/gpt-oss-120b/latest`                 |
| `YANDEX_BASE_URL`      | OpenAI-compatible endpoint                | `https://ai.api.cloud.yandex.net/v1`                    |
| `YANDEX_TEMPERATURE`   | Температура генерации                     | `0.4`                                                   |
| `YANDEX_MAX_TOKENS`    | Лимит токенов ответа                      | `12000`                                                 |

`.env.example` содержит имена переменных без реальных секретов. Пользователь создаёт `.env` локально.

---

## Жизненный цикл запроса

```text
Пользователь (терминал, prompt agent>)
        │
        ▼
   main.py ──────────► agent_runtime.py
                          │
                          ├── system prompt + задача + tools ──► Модель
                          │                                          │
                          │                  ┌───────────────────────┤
                          │                  ▼                       ▼
                          │           tool выбран?            финальный ответ ──► пользователю
                          │                  │
                          │                  ▼
                          │         проверка имени tool,
                          │         JSON-аргументов, пути,
                          │         расширения и границ папок
                          │                  │
                          │          ┌───────┴────────┐
                          │          ▼                ▼
                          │       разрешён         запрещён / ошибка
                          │          │                │
                          │          ▼                ▼
                          │     Python tool       сообщение об ошибке
                          │     выполняется       возвращается модели
                          │          │            (role: tool)
                          │          ▼
                          │     результат tool
                          │     (role: tool)
                          │          │
                          └──────────┘   (новая итерация, пока не превысит MAX_STEPS)
```

---

## Принципы безопасности

- **Разрешительный список tools:** модель может вызвать только заранее зарегистрированные функции (`read_lead_file`, `write_lead_review`).
- **Валидация аргументов:** runtime проверяет имя tool, JSON-объект аргументов, полноту обязательных аргументов, отсутствие лишних, путь, расширение и границы папок перед выполнением.
- **Изоляция выполнения:** tools выполняются в контролируемом Python-окружении; чтение ограничено `leads/*.md`, запись — `reviews/*.md`.
- **Изоляция файловой системы:** абсолютные пути и `..` запрещены; `.env`/`soul.md` недоступны; выход за `leads/` и `reviews/` отклоняется.
- **Изоляция секретов:** `.env` и произвольные файлы проекта недоступны агенту.
- **Цикл с обратной связью:** при ошибке модель получает описание проблемы и может повторить вызов с корректными данными.
- **Лимит шагов:** `MAX_STEPS` предотвращает бесконечный loop.

---

## Что не входит в runtime

- Не создавать Telegram-бота.
- Не добавлять RAG, MCP, web UI, SQLite, базу данных, внешние сервисы, deploy или production-настройки.
- Не выполнять shell-команды через агента.
- Не давать агенту интернет-доступ.
- Не читать `.env` и произвольные файлы проекта.
- Не добавлять долгосрочную память.
- Не создавать больше двух tools без отдельного изменения `spec.md`.
- Не превращать агента в универсального ассистента.