# Агент омниканального приёма — руководство разработчика

Полное описание архитектуры, структуры кода, потоков данных и **цветных схем взаимодействий** (Mermaid). Для быстрого старта см. [README.md](../README.md).

**О языке документа.** Текст на русском; имена файлов, функций, переменных окружения и полей API — как в коде (латиница). В прозе используются русские термины: «предпросмотр», «поставщик модели», «поля», «конвейер», «промежуточный слой».

---

## Содержание

1. [О проекте](#1-о-проекте)
2. [Архитектурные диаграммы](#2-архитектурные-диаграммы) — каталог схем и пояснения «зачем / что показывает»
3. [Стек](#3-стек)
4. [Инфраструктура Docker](#4-инфраструктура-docker)
5. [Ollama: назначение и работа без локальной модели](#5-ollama-назначение-и-работа-без-локальной-модели)
6. [Структура репозитория](#6-структура-репозитория)
7. [Путь HTTP-запроса](#7-путь-http-запроса)
   - [7.1. Сквозные цепочки вызовов](#71-сквозные-цепочки-вызовов)
8. [Ядро (`core`)](#8-ядро-core)
9. [Модуль `intake`](#9-модуль-intake)
10. [Модуль `text_channel`](#10-модуль-text_channel)
11. [Модуль `ai_chat`](#11-модуль-ai_chat)
12. [Модуль `analysis`](#12-модуль-analysis)
13. [Модуль `settings`](#13-модуль-settings)
14. [Модуль `health`](#14-модуль-health)
15. [Модель данных](#15-модель-данных)
16. [Клиентская часть](#16-клиентская-часть)
17. [HTTP API](#17-http-api)
18. [Настройки и переменные окружения](#18-настройки-и-переменные-окружения)
19. [Разработка](#19-разработка)
20. [Тестирование и непрерывная интеграция](#20-тестирование-и-непрерывная-интеграция)
21. [Точки расширения](#21-точки-расширения)
22. [Решение проблем](#22-решение-проблем)

---

## 1. О проекте

**Агент омниканального приёма** (Omnichannel Intake Agent) — веб-прототип приёма обращений из двух каналов:

| Канал | В интерфейсе | Идентификатор в БД | Смысл |
| ----- | ------------ | ------------------ | ----- |
| Ручная форма | «Форма» | `text` | Структурированные поля + вложения |
| ИИ-чат | «ИИ-чат» | `voice` (исторический идентификатор) | Пошаговый сценарий или диалог языковой модели с контрольным списком полей |

Оба канала сходятся в **единый конвейер** `intake.pipeline`: нормализация текста → анализ → сохранение заявки в PostgreSQL.

### Формат приложения

Модульный **синхронный монолит**: один процесс сервераа (FastAPI), одна БД, один клиент (Vue). Границы — доменные Python-модули, а не глобальные слои `services/` / `repositories/` (антипаттерн для этого проекта).

| Компонент | Роль |
| --------- | ---- |
| `nginx` | Прокси: `/` → клиент, `/api/` → сервер |
| `backend` | HTTP API, бизнес-логика, анализ, файлы на диске |
| `frontend` | Собранный клиент |
| `postgres` | Заявки, сессии чата, настройки, метаданные вложений |
| `ollama` | Контейнер в базовом Compose; при выборе `ollama` — HTTP к локальной модели для **ИИ-чата** и **анализа** |

### Ключевые доменные понятия

| Понятие | Описание |
| ------- | -------- |
| **IntakeRequest** | Заявка: тип, краткое содержание, детали, флаг «нужен оператор», канал, статус |
| **IntakePreview** | Результат анализа без записи в БД (предпросмотр перед созданием) |
| **CollectedSlots** | Словарь `str → str` собранных полей (имя, контакт, описание проблемы и т.д.) |
| **VoiceSession** | Сессия ИИ-чата: шаг сценария, собранные поля, статус |
| **VoiceTurn** | Одна реплика в чате: роль `bot` / `user`, текст, опционально вложения |
| **RuntimeSettings** | Итоговые настройки ИИ: слияние `.env` и таблицы `app_settings` |

### Принципы кода

- Маршруты FastAPI — тонкий слой: разбор входа, вызов сервиса, код ответа.
- Бизнес-правила — в `service.py`, `pipeline.py`, `dialogue.py` (чистые функции без БД).
- Доступ к БД — через `get_session()` внутри `session_scope()` (промежуточный слой на запрос).
- Фиксация транзакции (`commit`) — только на границе `session_scope`, не в репозиториях.
- Репозитории — **функции**, не классы.
- ИИ-чат: при `rule_based` — конечный автомат (`dialogue.py`); при `ollama` / `openai` — диалог языковой модели с тем же контрольным списком полей (`llm_dialogue.py` + `intake_flow.py`). Анализ заявки всегда через `intake.pipeline`.

### Быстрый навигатор: «где искать код»

| Задача / симптом | Начать с файла |
| ---------------- | -------------- |
| Не создаётся заявка из формы | `text_channel/service.py` → `intake/pipeline.py` |
| Чат не отвечает / 409 | `ai_chat/service.py :: reply_to_voice_session` |
| Не открывается окно предпросмотра | `intake_flow.py :: intake_ready_for_preview`, клиент `useAiChatSession.sendMessage` |
| Неверное краткое содержание / тип заявки | `analysis/rule_based.py` или `analysis/llm.py` |
| Ollama недоступна в «Настройках» | `analysis/health.py`, `settings/service.py` |
| Поля чата пустые / дублируются | `local_slot_sync.py`, `intake_checklist.py :: intake_slots_only` |
| Краткое содержание на EN при RU интерфейсе | `requestSummary.ts`, `session_locale.py`, промпты в `llm.py` |
| Файл не скачивается | `intake/attachment_router.py`, `upload_dir` в config |

Полные цепочки вызовов — [§7.1](#71-сквозные-цепочки-вызовов).

### Схема схождения каналов

**Зачем:** показать главную идею проекта — два разных канала ввода (форма и чат) не дублируют логику анализа и сохранения, а сходятся в один модуль `intake.pipeline`. Полезно при первом знакомстве и при добавлении третьего канала.

**Что на схеме:** стрелки от `text_channel` и `ai_chat` к конвейеру; отдельно — куда пишутся метаданные (PostgreSQL) и файлы (диск).

```mermaid
flowchart TB
    subgraph channels["Каналы входа"]
        TC["text_channel<br/>channel · text"]
        AC["ai_chat<br/>channel · voice"]
    end

    P["intake.pipeline<br/>нормализация · анализ · сохранение"]

    subgraph storage["Хранение"]
        DB[("PostgreSQL<br/>intake_requests")]
        FS[("Диск<br/>каталог загрузок")]
    end

    TC --> P
    AC --> P
    P --> DB
    TC --> FS
    AC --> FS

    classDef inputCh fill:#7C3AED,color:#fff,stroke:#5B21B6
    classDef pipeline fill:#2563EB,color:#fff,stroke:#1D4ED8
    classDef storeStyle fill:#059669,color:#fff,stroke:#047857

    class TC,AC inputCh
    class P pipeline
    class DB,FS storeStyle
```

---

## 2. Архитектурные диаграммы

Ниже — цветные схемы взаимодействий. Рендерятся в GitHub, GitLab, VS Code/Cursor (Mermaid) и в `/docs` интерфейсе документации API.

**Как пользоваться разделом.** Каждая схема отвечает на один конкретный вопрос — читать всё подряд не обязательно. Найдите свой вопрос в каталоге и откройте нужную диаграмму.

| № | Диаграмма | Вопрос | Когда смотреть |
| -- | --------- | ------ | -------------- |
| [§1](#схема-схождения-каналов) | Схождение каналов | Куда сходятся форма и чат? | Первое знакомство с проектом |
| [2.1](#21-контекст-системы) | Контекст системы | Какие сервисы в Docker и что снаружи? | Деплой, отладка сети |
| [2.2](#22-модули-сервера-и-правила-зависимостей) | Модули сервера | Кто от кого зависит в коде? | Рефакторинг, новый модуль |
| [2.3](#23-поток-текстовой-формы) | Поток формы | Что происходит при предпросмотре и создании заявки? | Баги в текстовой форме |
| [2.4](#24-поток-ии-чата) | Поток чата (пошаговый сценарий) | Жизненный цикл сессии по шагам? | Баги чата в `rule_based` |
| [2.5](#25-состояния-сессии-чата) | Состояния сессии | Когда `active` / `pending_confirm` / `completed`? | 409, окно предпросмотра |
| [2.6](#26-выбор-поставщика-анализа) | Поставщик анализа | Как выбирается rule_based / ollama / openai? | Ошибки анализа, откат |
| [2.7](#27-путь-http-запроса-через-промежуточный-слой) | HTTP + промежуточный слой | Где открывается сессия БД? | `DB session is not open` |
| [2.8](#28-клиент--api--экраны) | Клиент и API | Какой экран какой `api/*` вызывает? | Клиент, новый экран |
| [2.9](#29-возможности-системы) | Возможности | Что реально есть в продукте? | Обзор возможностей |
| [2.10](#210-единый-контракт-результата) | Контракт результата | Какой JSON у заявки из любого канала? | API, интеграции |
| [2.11](#211-два-слоя-ии-чата-и-анализа) | Два слоя ИИ | Чем диалог чата отличается от анализа? | Режим языковой модели |
| [§4](#схема-сети) | Схема сети Docker | Как nginx маршрутизирует запросы? | Локальный запуск |
| [§7.1](#71-сквозные-цепочки-вызовов) | Цепочки A–I | Какая функция вызывает какую? | Точечная отладка |
| [§11](#два-режима-диалога) | Режимы диалога | пошаговый сценарий или модель на каждом ответе? | Ветвление в `service.py` |
| [§15](#15-модель-данных) | ER-диаграмма | Какие таблицы и связи в БД? | Миграции, SQL |
| [§18](#приоритет-настроек-ai) | Приоритет настроек | Что берётся из `.env`, что из интерфейса? | «Настройки», поставщик модели |

**Легенда цветов:**

| Цвет | Слой | Примеры |
| ---- | ---- | ------- |
| 🟣 Фиолетовый | Каналы входа | `text_channel`, `ai_chat` |
| 🔵 Синий | Конвейер и API | `intake.pipeline`, роутеры |
| 🟢 Зелёный | Данные | PostgreSQL, файлы на диске |
| 🟠 Оранжевый | Внешние модели | Ollama, OpenAI |
| ⚫ Сланцевый | Инфраструктура | nginx, Docker |
| 🟦 Индиго | Клиент | Vue |

### 2.1. Контекст системы

**Зачем:** «карта местности» — из чего состоит работающий стек и какие внешние зависимости есть. Нужна при первом запуске, настройке продакшен и когда запрос «не доходит» до сервера.

**Что на схеме:** браузер ходит только в nginx; nginx раздаёт клиент и проксирует API; сервер пишет в PostgreSQL и по HTTP обращается к Ollama (в Compose) и OpenAI (опционально, из интернета).

```mermaid
flowchart TB
    subgraph browser["Браузер"]
        UI["Vue: заявки · приём · настройки"]
    end

    subgraph docker["Docker Compose"]
        NGX["nginx :80"]
        BE["сервер FastAPI :8000"]
        FE["статика клиента"]
        PG[("PostgreSQL 16")]
        OL["Ollama :11434"]
    end

    OAI["OpenAI API<br/>опционально"]

    UI -->|HTTP| NGX
    NGX -->|/api/v1/*| BE
    NGX -->|/*| FE
    BE --> PG
    BE -.->|HTTP чат + анализ| OL
    BE -.->|HTTPS анализ| OAI

    classDef frontend fill:#4F46E5,color:#fff,stroke:#3730A3
    classDef infra fill:#64748B,color:#fff,stroke:#475569
    classDef backend fill:#0891B2,color:#fff,stroke:#0E7490
    classDef db fill:#059669,color:#fff,stroke:#047857
    classDef ai fill:#D97706,color:#fff,stroke:#B45309

    class UI frontend
    class NGX,FE infra
    class BE backend
    class PG db
    class OL,OAI ai
```

### 2.2. Модули сервера и правила зависимостей

**Зачем:** показать границы Python-модулей и направление зависимостей — чтобы не тянуть `analysis` из `dialogue` или БД из чистой логики.

**Что на схеме:** HTTP-адаптеры (`router → service`) сверху; домен (`intake`, `dialogue`) в центре; `analysis` и хранилища снизу. Пунктир к Ollama/OpenAI — только при выбранном поставщике.

```mermaid
flowchart TB
    subgraph edge["HTTP-адаптеры"]
        TC["text_channel<br/>router - service"]
        AC["ai_chat<br/>router - service"]
        ST["settings"]
        HL["health"]
    end

    subgraph domain["Домен"]
        IP["intake.pipeline<br/>предпросмотр / запись"]
        IR["intake.repository<br/>заявки, вложения"]
        DL["ai_chat.dialogue<br/>чистая логика, без БД"]
    end

    subgraph analysis_layer["Анализ текста"]
        AF["analysis.factory"]
        RB["rule_based"]
        OL["ollama"]
        OA["openai"]
    end

    PG[("PostgreSQL")]
    DISK[("upload_dir")]

    TC --> IP
    AC --> DL
    AC --> IP
    IP --> AF
    AF --> RB
    AF --> OL
    AF --> OA
    IP --> IR
    TC --> IR
    AC --> IR
    IR --> PG
    TC --> DISK
    AC --> DISK
    ST --> AF

    classDef adapter fill:#7C3AED,color:#fff,stroke:#5B21B6
    classDef domain fill:#2563EB,color:#fff,stroke:#1D4ED8
    classDef analysis fill:#D97706,color:#fff,stroke:#B45309
    classDef dataStyle fill:#059669,color:#fff,stroke:#047857

    class TC,AC,ST,HL adapter
    class IP,IR,DL domain
    class AF,RB,OL,OA analysis
    class PG,DISK dataStyle
```

**Правило:** `router → service → intake.pipeline → analysis`. Модуль `dialogue` не обращается к БД и HTTP — только чистые функции.

### 2.3. Поток текстовой формы

**Зачем:** пошаговый сценарий от клика «Предпросмотр» / «Создать» до записи в БД. Сверяйте с ним логи и точек останова при багах в `text_channel`.

**Что на схеме:** два прохода — сначала `preview` (анализ без INSERT), затем `run` (анализ + заявка + файлы). Оба идут через `intake.pipeline`.

```mermaid
sequenceDiagram
    autonumber
    box rgba(79,70,229,0.12) Клиент
        participant UI as Интерфейс Vue
    end
    box rgba(8,145,178,0.12) Сервер
        participant T as text_channel
        participant P as intake.pipeline
        participant A as analysis
        participant R as intake.repository
    end
    box rgba(5,150,105,0.12) Хранилище
        participant FS as каталог загрузок
        participant DB as PostgreSQL
    end

    UI->>T: POST /intake/text/preview (multipart)
    T->>T: parse_text_intake_form
    T->>P: preview_intake_pipeline(IntakeInput)
    P->>A: analyzer(text, collected)
    A-->>P: AnalysisResult
    P-->>T: IntakePreview
    T-->>UI: JSON предпросмотра

    UI->>T: POST /intake/text (multipart + files)
    T->>P: run_intake_pipeline
    P->>A: analyzer
    A-->>P: AnalysisResult
    P->>R: save_intake_request
    R->>DB: INSERT intake_requests
    T->>FS: save_upload_file × N
    T->>DB: INSERT intake_attachments
    T-->>UI: 201 IntakeRequestDetail
```

### 2.4. Поток ИИ-чата

**Зачем:** общая временная шкала сессии чата — от создания до заявки в БД. Упрощённый вариант для режима **rule_based** (пошаговый сценарий через `dialogue.py`).

**Что на схеме:** цикл ответов пока `active`; когда поля собраны — предпросмотр (`pending_confirm`); после подтверждения — `run_intake_pipeline` и `completed`. Для режима языковой модели см. [§2.11](#211-два-слоя-ии-чата-и-анализа) и [цепочку E](#цепочка-e-ии-чат--ответ-в-режиме-llm-ollama--openai).

```mermaid
sequenceDiagram
    autonumber
    box rgba(79,70,229,0.12) Клиент
        participant UI as Интерфейс Vue
    end
    box rgba(124,58,237,0.12) ИИ-чат
        participant C as ai_chat.service
        participant D as dialogue
    end
    box rgba(8,145,178,0.12) Конвейер
        participant P as intake.pipeline
        participant A as analysis
    end
    participant DB as PostgreSQL

    UI->>C: POST /ai-chat/sessions
    C->>DB: INSERT voice_session
    C->>D: get_bot_message(ask_name)
    C->>DB: INSERT voice_turn (bot)
    C-->>UI: первый вопрос

    loop пока status = active
        UI->>C: POST .../reply (multipart)
        C->>D: apply_user_reply
        D-->>C: next_step / done
        C->>DB: INSERT voice_turn (user) + attachments
        alt ещё есть шаги
            C-->>UI: следующий вопрос бота
        else все поля собраны
            C->>P: preview_intake_pipeline
            P->>A: analyzer
            C-->>UI: intake_preview + pending_confirm
        end
    end

    UI->>C: POST .../confirm
    C->>P: run_intake_pipeline(channel=voice)
    P->>A: analyzer
    P->>DB: INSERT intake_request
    C->>DB: status = completed
    C-->>UI: request_id + деталь заявки
```

### 2.5. Состояния сессии чата

**Зачем:** объяснить поле `voice_sessions.status` и HTTP-коды 409 — когда можно отправлять ответ, когда открыта окно предпросмотра, когда сессия закрыта.

**Что на схеме:** конечный автомат `active` → `pending_confirm` → `completed`; возврат из предпросмотра в `active` через `dismiss-preview` или новый ответ.

```mermaid
stateDiagram-v2
    [*] --> active: POST /sessions

    active --> active: reply, следующий шаг
    active --> pending_confirm: reply, все поля собраны

    pending_confirm --> active: reply (изменить ответ)
    pending_confirm --> completed: POST /confirm, заявка создана

    completed --> [*]

    note right of active
        dialogue.py управляет шагами:
        имя - контакт - проблема - звонок - необязательные поля
    end note

    note right of pending_confirm
        Показан IntakePreview.
        Окно предпросмотра открывается автоматически
        (ответ done=true). Языковая модель может
        продолжать диалог после отмены предпросмотра.
    end note
```

### 2.6. Выбор поставщика анализа

**Зачем:** показать ветвление в `analysis.factory` — откуда берётся `rule_based`, когда идёт HTTP к языковой модели, когда срабатывает откат на правила.

**Что на схеме:** каждый вызов `preview_intake_pipeline` / `run_intake_pipeline` читает `RuntimeSettings` и выбирает анализатор. Ошибка Ollama/OpenAI при `AI_FALLBACK_TO_RULE_BASED=true` не роняет запрос.

```mermaid
flowchart TD
    START(["Запрос анализа<br/>предпросмотр или запись"])
    RS["get_runtime_settings()<br/>.env + app_settings"]
    FACT["analysis.factory<br/>get_analyzer()"]
    CHOICE{ai_provider?}

    RB["rule_based<br/>всегда без сети"]
    OL["ollama<br/>HTTP /v1/chat/completions"]
    OA["openai<br/>HTTPS api.openai.com"]

    OK["AnalysisResult"]
    FAIL{откат на<br/>rule_based?}
    FB["analyze_rule_based"]

    START --> RS --> FACT --> CHOICE
    CHOICE -->|rule_based| RB --> OK
    CHOICE -->|ollama| OL
    CHOICE -->|openai| OA
    OL -->|успех| OK
    OA -->|успех| OK
    OL -->|ошибка| FAIL
    OA -->|ошибка| FAIL
    FAIL -->|true| FB --> OK
    FAIL -->|false| ERR(["HTTP 502"])

    classDef start fill:#64748B,color:#fff
    classDef settings fill:#0891B2,color:#fff
    classDef provider fill:#D97706,color:#fff
    classDef ok fill:#059669,color:#fff
    classDef err fill:#DC2626,color:#fff

    class START start
    class RS,FACT settings
    class RB,OL,OA,FB provider
    class OK ok
    class ERR err
```

### 2.7. Путь HTTP-запроса через промежуточный слой

**Зачем:** понять, где создаётся SQLAlchemy-сессия и почему `/health` не требует БД. Нужно при ошибках `get_session()` и при добавлении новых роутеров.

**Что на схеме:** цепочка nginx → CORS → `db_session_middleware` → `session_scope` → маршрутизатор → service → `get_session()` из ContextVar → фиксация при успехе.

```mermaid
flowchart TD
    B["Браузер"] --> N["nginx :80"]
    N -->|/api/v1/*| CORS["CORSMiddleware"]
    CORS --> MW{"промежуточный слой БД<br/>путь /api/v1/health ?"}

    MW -->|да| H["health router<br/>без сессии БД"]
    MW -->|нет| SS["session_scope()<br/>открыть - выполнить - зафиксировать/откатить"]

    SS --> R["router модуля"]
    R --> S["service"]
    S --> P["pipeline / repository / dialogue"]
    P --> GS["get_session()<br/>ContextVar"]
    GS --> JSON["Pydantic - JSON"]

    classDef infra fill:#64748B,color:#fff
    classDef mw fill:#0891B2,color:#fff
    classDef app fill:#2563EB,color:#fff

    class B,N infra
    class CORS,MW,SS,GS mw
    class R,S,P,H,JSON app
```

### 2.8. Клиент ↔ API ↔ экраны

**Зачем:** связать URL в браузере с файлами `frontend/src/api/*` и маршрутами сервера — чтобы быстро найти, кто шлёт запрос при баге на конкретном экране.

**Что на схеме:** четыре Vue-экран; `/intake` разветвляется на текстовую панель и чат; каждая панель ходит в свой API-модуль.

```mermaid
flowchart LR
    subgraph views["экраны Vue"]
        V1["/ Requests"]
        V2["/intake"]
        V3["/requests/:id"]
        V4["/settings"]
    end

    subgraph panels["Панели приёма"]
        TP["TextIntakePanel"]
        CP["AiChatIntakePanel"]
    end

    subgraph api["модули api/*"]
        AR["requests.ts"]
        AA["aiChat.ts"]
        AS["settings.ts"]
    end

    BE["FastAPI /api/v1"]

    V1 --> AR --> BE
    V2 --> TP --> AR
    V2 --> CP --> AA --> BE
    V3 --> AR --> BE
    V4 --> AS --> BE

    classDef view fill:#4F46E5,color:#fff
    classDef panel fill:#7C3AED,color:#fff
    classDef client fill:#6366F1,color:#fff
    classDef server fill:#0891B2,color:#fff

    class V1,V2,V3,V4 view
    class TP,CP panel
    class AR,AA,AS client
    class BE server
```

### 2.9. Возможности системы

**Зачем:** зафиксировать состав продукта — только то, что реально реализовано. Отделяет базовый режим без внешних API от функций, которые включаются выбором `ollama` / `openai` в «Настройках».

**Что на схеме:** зелёный блок — работает всегда; оранжевый — дополнительно при поставщике языковой модели (диалог чата + анализ заявки).

```mermaid
flowchart TB
    subgraph core_features["Основной функционал"]
        R1["Текстовая форма: предпросмотр и создание заявки"]
        R2["ИИ-чат: сценарий или диалог модели"]
        R3["Анализ rule_based (без сети)"]
        R4["Заявки: список, деталь, статусы"]
        R5["Настройки: поставщик, ключи, адрес API"]
        R6["Диктовка в чате: диктовка в браузере"]
    end

    subgraph with_llm["При ollama / openai"]
        O1["диалог языковой модели и извлечение полей"]
        O2["Анализ заявки через HTTP"]
    end

    classDef coreStyle fill:#059669,color:#fff
    classDef llmStyle fill:#D97706,color:#fff

    class R1,R2,R3,R4,R5,R6 coreStyle
    class O1,O2 llmStyle
```

| Область | Что делает |
| ------- | ---------- |
| Текстовая форма | Поля, предпросмотр, создание заявки, вложения |
| ИИ-чат | пошаговый сценарий или диалог языковой модели, реплики, автоматический предпросмотр, подтверждение → конвейер |
| Анализ | `rule_based` по умолчанию; Ollama / OpenAI при выборе в «Настройках» |
| Заявки | Список, карточка, статусы open/completed |
| Диктовка | Распознавание речи в браузере → текст в поле ввода чата |

### 2.10. Единый контракт результата

Оба канала после `intake.pipeline` дают одинаковую форму. В БД у чата `channel = "voice"` (исторический идентификатор), в интерфейсе — «ИИ-чат».

**Зачем:** показать, что форма и чат — разный ввод, но **одинаковый выход**: таблица `intake_requests` и JSON с полями `request_type`, `summary`, `details`, `needs_human`.

**Что на схеме:** оба канала сходятся в `intake.pipeline`; ниже — обязательные поля контракта. Пример JSON — эталон ответа API.

```mermaid
flowchart LR
    T["text_channel"] --> IP["intake.pipeline"]
    A["подтверждение чата"] --> IP
    IP --> R["IntakeResult / IntakeRequest"]

    subgraph contract["Контракт"]
        direction TB
        C1["channel: text или voice"]
        C2["request_type: billing, support, ..."]
        C3["summary + details"]
        C4["needs_human: bool"]
    end

    R --> contract

    classDef inputCh fill:#7C3AED,color:#fff
    classDef pipe fill:#2563EB,color:#fff
    classDef result fill:#059669,color:#fff

    class T,A inputCh
    class IP pipe
    class R,C1,C2,C3,C4 result
```

```json
{
  "channel": "text",
  "request_type": "billing",
  "summary": "Клиент сообщает о двойном списании.",
  "details": {
    "customer_name": "Иван",
    "contact": "+38269123456",
    "issue_description": "Списали дважды за март"
  },
  "needs_human": true
}
```

### 2.11. Два слоя ИИ-чата и анализа

В проекте **два независимых слоя**, которые часто путают:

| Слой | Когда работает | Модули | Задача |
| ---- | -------------- | ------ | ------ |
| **Диалог чата** | Каждый ответ в сессии | `dialogue.py` (пошаговый сценарий) **или** `llm_dialogue.py` (языковая модель) | Собрать поля контрольного списка, вести специалиста |
| **Анализ заявки** | предпросмотр / подтверждение / запись | `intake.pipeline` → `analysis/*` | Классификация, краткое содержание, детали, `needs_human` |

**Зачем диаграмма:** визуально разделить «бот задаёт вопросы» и «система классифицирует заявку» — это разные вызовы кода и разное время жизни.

**Что на схеме:** верх — сбор полей на каждом ответе; низ — единый анализ только когда контрольный список готов или пользователь подтвердил предпросмотр.

```mermaid
flowchart TB
    subgraph chatLayer["Слой диалога"]
        UI["Специалист в чате"]
        MODE{ai_provider?}
        FSM["dialogue.py<br/>шаги ask_*"]
        LLM["llm_dialogue.py<br/>request_llm_chat_turn"]
        FLOW["intake_flow.py<br/>required - optional offer - optional"]
        UI --> MODE
        MODE -->|rule_based| FSM
        MODE -->|ollama / openai| LLM
        FSM --> SLOTS["CollectedSlots в voice_session.collected_data"]
        LLM --> FLOW --> SLOTS
    end

    subgraph analysis_layer["Слой анализа"]
        TXT["Транскрипт + поля"]
        P["intake.pipeline"]
        AN["analysis.factory - rule_based, ollama, openai"]
        TXT --> P --> AN
    end

    SLOTS -->|intake_ready_for_preview| TXT
    SLOTS -->|POST confirm| TXT

    classDef chatStyle fill:#7C3AED,color:#fff
    classDef analysisStyle fill:#D97706,color:#fff

    class UI,MODE,FSM,LLM,FLOW,SLOTS chatStyle
    class TXT,P,AN analysisStyle
```

**Важно:** при `ollama` / `openai` языковая модель участвует **и** в диалоге чата, **и** (тем же или другим вызовом) в извлечении полей из транскрипта. Финальный `IntakePreview` всё равно строится через `preview_intake_pipeline`, а не «напрямую из ответа чата».

---

## 3. Стек

### Сервер (`backend/pyproject.toml`, версия 1.0.0)

| Пакет | Назначение |
| ----- | ---------- |
| FastAPI | HTTP API, OpenAPI |
| SQLAlchemy 2 + psycopg | Синхронная ORM, PostgreSQL |
| Alembic | Миграции схемы |
| Pydantic / pydantic-настройки | Схемы API и конфигурация |
| httpx | Синхронные запросы к Ollama и OpenAI |
| python-составной запрос | Загрузка файлов (составной запрос) |

**Разработка:** pytest, ruff, mypy  
**Менеджер пакетов:** [uv](https://docs.astral.sh/uv/)

### Клиент (`frontend/package.json`, версия 1.0.0)

| Пакет | Назначение |
| ----- | ---------- |
| Vue 3.5 + TypeScript | Веб-клиент |
| Vite 6 | Сборка |
| Tailwind CSS 4 | Стили |
| vue-маршрутизатор | Маршруты |
| @heroicons/vue | Иконки |

Локализация — собственные файлы `i18n/locales/ru.ts` и `en.ts` (без vue-i18n).

### Инфраструктура

PostgreSQL 16 · nginx · Docker Compose · mise · Ollama (контейнер в базовом стеке)

### Кроссплатформенность

Хост может быть **Linux, macOS или Windows**. Bash-скрипты для запуска не используются — только `docker compose` и Python (`scripts/setup_env.py`).

| ОС | Docker | Заметки |
| -- | ------ | ------- |
| Linux | Docker Engine + Compose V2 | Нативный вариант |
| macOS | Docker Desktop | Intel и Apple Silicon |
| Windows | Docker Desktop + WSL2 | WSL2 рекомендуется для volume и скорости |

Shell-скрипты в репозитории (`infra/ollama/entrypoint.sh`) выполняются **внутри Linux-контейнера**, не на хосте. Пути в `docker-compose.yml` — относительные, работают на всех ОС.

---

## 4. Инфраструктура Docker

Файл `docker-compose.yml` — единственный compose-файл для разработки и продакшена. Сервисы: `postgres`, `backend`, `frontend`, `nginx`, `ollama`.

### Схема сети

Подробная цветная схема — в [§2.1](#21-контекст-системы). Ниже — **маршрутизация запросов** внутри Docker: куда nginx отправляет `/` и `/api/*`, какие внутренние порты у сервисов.

**Зачем:** отличить «клиент не грузится» (nginx → клиент) от «API 502» (nginx → сервер) и понять, почему Ollama не торчит наружу (только `expose` внутри сети Compose).

```mermaid
flowchart LR
    B["Браузер<br/>localhost:80"] --> N["nginx"]

    N -->|"/api/*"| BE["backend:8000<br/>FastAPI"]
    N -->|"/"| FE["клиент:80<br/>Vue"]

    BE --> PG[("postgres:5432")]
    BE -.->|HTTP| OL["ollama:11434"]
    BE -.->|HTTPS| OAI["api.openai.com"]

    classDef browser fill:#4F46E5,color:#fff
    classDef infra fill:#64748B,color:#fff
    classDef backend fill:#0891B2,color:#fff
    classDef db fill:#059669,color:#fff
    classDef ai fill:#D97706,color:#fff

    class B browser
    class N,FE infra
    class BE backend
    class PG db
    class OL,OAI ai
```

### Сервисы

| Сервис | Порт снаружи | `env_file` | Назначение |
| ------ | ------------- | ---------- | ---------- |
| `postgres` | — | `.env` | БД `intake` |
| `backend` | — (expose 8000) | `.env` | FastAPI |
| `frontend` | — | — | Собранный клиент |
| `nginx` | **80** | — | Единая точка входа |
| `ollama` | — (expose 11434) | — | Локальный сервер языковых моделей |

### Файл `.env`

Обязателен для Compose (`env_file: .env`). При `mise run dev` / `mise run up` файл создаётся из `.env.example`, если его ещё нет (`scripts/setup_env.py`).

На продакшене отредактируйте `.env`: пароль БД, `DOCS_ENABLED=false`, `CORS_ORIGINS`.

### nginx (`infra/nginx/nginx.conf`)

- `location /api/` → `proxy_pass http://backend` (префикс `/api` сохраняется).
- `location /` → статика клиента.
- Заголовки `X-Real-IP`, `X-Forwarded-*` для корректных ссылок за прокси.

---

## 5. Ollama: назначение и работа без локальной модели

### Что такое Ollama в этом проекте

**Ollama** — отдельный контейнер с локальным сервером языковых моделей. Сервер **не встраивает** модель в свой процесс: он делает обычный HTTP-запрос на адрес `OLLAMA_BASE_URL` (в Docker: `http://ollama:11434`).

При выборе `ollama` сервер обращается к Ollama по HTTP в двух контурах:

1. **ИИ-чат** (`llm_dialogue.py`) — реплики бота и извлечение полей из транскрипта.
2. **Анализ заявки** (`analysis/ollama.py` → `request_chat_analysis`) — предпросмотр и подтверждение через `intake.pipeline`.

При `rule_based` HTTP к Ollama не вызывается. Диктовка в чате — распознавание речи в браузере (`useSpeechToText`).

### Как сервер обращается к Ollama

1. В «Настройках» выбран поставщик `ollama` (`RuntimeSettings.ai_provider`).
2. Фабрика `analysis/factory.py` возвращает функцию-анализатор из `build_ollama_analyzer`.
3. `request_chat_analysis` отправляет POST на `{OLLAMA_BASE_URL}/v1/chat/completions` в формате, совместимом с OpenAI API.
4. Модель возвращает JSON: `request_type`, `summary`, `details`, `needs_human`.
5. Ответ разбирается в `AnalysisResult` и попадает в заявку через `intake.pipeline`.

Проверка доступности: `GET {base_url}/api/tags` (`analysis/health.py`, `check_ollama_available`). Используется в экране настроек (`ollama_available`) и при валидации смены поставщика.

### Веб-настройки и управление RAM

Переключатель поставщика модели и остальные параметры применяются после **Сохранить** (`PATCH /settings`):

| Выбор в интерфейсе | Сервер |
| ---------- | ------- |
| **Ollama** | фоновый `pull` + прогрев модели в RAM |
| **rule_based** / **openai** | `keep_alive: 0` — выгрузка модели из RAM |

Контейнер Ollama в `docker-compose.yml` (разработка и продакшен). Модель в RAM — через веб-настройки.

**Продакшен:** тот же `mise run up`. Отличие — значения в `.env` (пароль, `DOCS_ENABLED=false`, `CORS_ORIGINS`).

Поля API: `ollama_available`, `ollama_model_loaded`. Интерфейс опрашивает статус каждые 5 с.

Модель по умолчанию: `llama3.2:1b` (`OLLAMA_MODEL` в `.env`).

### Когда Ollama недоступна

| Ситуация | Поведение системы |
| -------- | ----------------- |
| Контейнер `ollama` не запущен или unhealthy | `check_ollama_available` → `false` |
| В «Настройки» выбран `rule_based` | Ollama не вызывается |
| Выбран `ollama`, но сервер недоступен | PATCH настройки → «ollama is not available» |
| Во время анализа Ollama упал | При `AI_FALLBACK_TO_RULE_BASED=true` → `analyze_rule_based` |
| Не хватает RAM / диска | подтягивание или inference падает; откат на `rule_based` |

Если в `.env` уже был `AI_PROVIDER=rule_based`, обновите на `ollama` или пересоздайте: `cp .env.example .env`.

### ИИ-чат и Ollama

| Этап | `rule_based` (локально) | `ollama` / `openai` |
| ---- | ----------------------- | ------------------- |
| Диалог | сценарий по шагам (`dialogue.py`) | языковая модель ведёт тот же контрольный список полей (`intake_checklist.py`) |
| Поля | по шагам + `local_slot_sync.py` | извлечение полей моделью из транскрипта |
| Ollama / API | не нужны | нужен выбранный поставщик |
| Оформление | после сценария → предпросмотр | когда контрольный список готов — автоматически предпросмотр и окно предпросмотра |
| Подтверждение | `POST …/confirm` → заявка в БД | то же |

При сбое Ollama в чате и `AI_FALLBACK_TO_RULE_BASED=true` ответ строится по правилам.

---

## 6. Структура репозитория

**Зачем дерево:** навигация по папкам — где лежит домен сервера, клиент, инфраструктура. Комментарии справа — роль каталога, не полный список файлов.

```text
omnichannel-intake-agent/
├── backend/
│   ├── src/app/
│   │   ├── main.py              # Точка входа FastAPI
│   │   ├── core/                # Конфиг, БД, промежуточный слой, миграции
│   │   ├── health/              # /health, /ready
│   │   ├── intake/              # Конвейер, заявки, вложения
│   │   ├── text_channel/        # API ручной формы
│   │   ├── ai_chat/             # API ИИ-чата, диалог
│   │   ├── analysis/            # rule_based, ollama, openai
│   │   └── settings/            # Настройки AI в БД
│   ├── migrations/versions/     # Alembic
│   ├── tests/                   # unit + integration
│   └── pyproject.toml
├── frontend/src/
│   ├── api/                     # HTTP-клиент
│   ├── composables/             # Логика экранов
│   ├── components/              # Vue-компоненты
│   ├── views/                   # Страницы
│   ├── types/                   # TypeScript-типы API
│   └── i18n/                    # RU / EN строки
├── infra/
│   ├── nginx/nginx.conf
│   └── ollama/entrypoint.sh     # запуск и загрузка модели при старте
├── docs/
├── docker-compose.yml           # prod + base (ollama included)
├── scripts/setup_env.py         # кроссплатформенный setup .env
├── .mise.toml
├── .env.example                 # единственный шаблон → .env
├── README.md
└── CHANGELOG.md
```

---

## 7. Путь HTTP-запроса

Цветная схема промежуточного слоя — [§2.7](#27-путь-http-запроса-через-промежуточный-слой). Ниже — **тот же путь текстом** (удобно копировать в заметки при отладке).

**Зачем:** краткий перечень шагов «куда смотреть», если запрос завис или упал — от nginx до фиксации в БД.

```text
1. Браузер → nginx:80
2. nginx → backend:8000 (для /api/...)
3. CORSMiddleware (разрешённые origin из CORS_ORIGINS)
4. db_session_middleware:
      - /api/v1/health — без сессии БД
      - остальные пути — with session_scope(): открыть Session, commit/rollback, закрыть
5. Маршрут модуля (router) → service → pipeline / repository
6. get_session() внутри repository читает Session из ContextVar
7. Ответ Pydantic → JSON
```

**Важно:** маршруты объявлены как обычные `def`, не `async def` (v1): БД и httpx — синхронные. Исключение — асинхронные обработчики, где читаются `UploadFile` (загрузка файлов).

---

### 7.1. Сквозные цепочки вызовов

Ниже — **пошаговые цепочки**: от HTTP-запроса до конкретных функций. Используйте их, когда нужно понять «кто кого вызывает» и где искать баг.

**Каталог цепочек:**

| Цепочка | Сценарий | С чего начать в коде |
| ------- | -------- | -------------------- |
| [Каркас](#каркас-любого-api-запроса-кроме-health) | Любой API-запрос | `db_middleware.py` → `router` → `service` |
| [A](#цепочка-a-текстовая-форма--предпросмотр-без-записи-в-бд) | предпросмотр формы | `text_channel/router.py` |
| [B](#цепочка-b-текстовая-форма--создание-заявки) | Создание заявки из формы | `text_channel/service.py :: create_text_intake` |
| [C](#цепочка-c-ии-чат--создание-сессии) | Новый чат | `ai_chat/service.py :: create_voice_session` |
| [D](#цепочка-d-ии-чат--ответ-в-режиме-rule_based-fsm) | ответ, сценарий | `dialogue.py`, `reply_parser.py` |
| [E](#цепочка-e-ии-чат--ответ-в-режиме-llm-ollama--openai) | ответ модели | `llm_dialogue.py`, `intake_flow.py` |
| [F](#цепочка-f-подтверждение-чата--заявка-в-бд) | подтверждение → заявка | `_finalize_session` |
| [G](#цепочка-g-intakepipeline-изнутри) | Общий конвейер | `intake/pipeline.py` |
| [H](#цепочка-h-настройки-ai-настройки) | «Настройки» | `settings/service.py` |
| [I](#цепочка-i-клиент--состояние-чата-для-каждой-сессии) | Интерфейс чата | `useAiChatSession.ts` |

---

#### Каркас любого API-запроса (кроме `/health`)

**Зачем:** шаблон для любого нового маршрута — все пути (кроме проверки живости) проходят через `session_scope`.

```text
nginx → FastAPI app
  → CORSMiddleware
  → db_session_middleware
       ├─ /api/v1/health → health.router (без БД)
       └─ иначе session_scope()  ← открывает SQLAlchemy Session в ContextVar
            → router.<handler>   ← тонкий слой: парсинг, HTTP-коды
                 → service.<fn>  ← оркестрация, бизнес-правила
                      → repository.* / pipeline.* / dialogue.*
                           → get_session()  ← та же Session из ContextVar
                      → commit в конце session_scope
  → Pydantic response → JSON
```

**Правило поиска:** начинайте с `router.py` нужного модуля → сразу смотрите `service.py` → оттуда следуйте по именам функций.

---

#### Цепочка A: текстовая форма — предпросмотр (без записи в БД)

**Триггер:** пользователь нажимает «Предпросмотр» в `TextIntakePanel`.

```text
Vue TextIntakePanel
  → api/requests.ts :: previewTextIntake(formData)
  → POST /api/v1/intake/text/preview  (multipart)

text_channel/router.py :: post_text_intake_preview
  → Depends(_parse_text_intake_form)     # все поля Form + File из multipart
  → text_channel/validation.py :: parse_text_intake_form
       # проверка обязательных полей, 422 при ошибке
  → text_channel/service.py :: preview_text_intake
       → payload.build_text_collected / build_text_raw
       → intake/pipeline.py :: preview_intake_pipeline(IntakeInput(channel="text", ...))
            → get_runtime_settings()
            → analysis/factory.py :: get_analyzer(runtime)
            → analyzer(normalized_text, collected)   # rule_based | ollama | openai
            → IntakePreview (без INSERT)
  ← JSON IntakePreview → окно предпросмотра в клиенте
```

**Зачем предпросмотр:** показать краткое содержание и детали до создания заявки; БД не трогаем.

---

#### Цепочка B: текстовая форма — создание заявки

**Триггер:** подтверждение в окне предпросмотра.

```text
POST /api/v1/intake/text  (multipart + files)

text_channel/service.py :: create_text_intake
  → run_intake_pipeline(IntakeInput(...))     # тот же анализ, что в preview
       → save_intake_request(IntakeRequest)   # INSERT intake_requests
  → intake/attachments.py :: persist_intake_attachments
       → save_upload_file × N                # диск + INSERT intake_attachments
  ← 201 IntakeRequestDetail
```

**Отличие от предпросмотр:** один вызов `run_intake_pipeline` вместо `preview_intake_pipeline` + запись файлов.

---

#### Цепочка C: ИИ-чат — создание сессии

**Триггер:** «Новый чат» в `AiChatIntakePanel`.

```text
useAiChatSession.createNew()
  → api/aiChat.ts :: createAiChatSession(locale)
  → POST /api/v1/ai-chat/sessions?locale=ru

ai_chat/router.py :: post_voice_session
  → ai_chat/service.py :: create_voice_session(client_key, locale)
       → get_runtime_settings()
       → parse_locale(locale) → DialogueLocale

       ┌─ uses_llm_chat(runtime) == true  (provider ollama | openai)
       │    → _create_llm_voice_session(...)
       │         → save_voice_session(VoiceSession, current_step="llm")
       │         → request_llm_chat_turn(...)   # первое приветствие от LLM
       │         → _record_turn(bot)            # INSERT voice_turns
       │
       └─ иначе (rule_based)
            → save_voice_session(current_step=INITIAL_STEP="ask_name")
            → get_bot_message(INITIAL_STEP)     # шаблон из prompts.py
            → _record_turn(bot)
  ← VoiceSessionCreateResponse { session_id, bot_message, step }
```

**Зачем `client_key`:** заголовок `X-Client-Key` из `localStorage` — изоляция списка сессий между браузерами без авторизации.

---

#### Цепочка D: ИИ-чат — ответ в режиме rule_based (пошаговый сценарий)

**Триггер:** отправка сообщения (и опционально файлов) в активной сессии.

```text
useAiChatSession.sendMessage(text, files)
  → POST /api/v1/ai-chat/sessions/{id}/reply  (multipart)

ai_chat/service.py :: reply_to_voice_session  [async]
  → get_voice_session(session_id)             # 404 / 409 если completed / pending_confirm
  → is_llm_intake_mode? / is_llm_dialogue_step? → если нет, идём по FSM:

  1. parse_active_step(session.current_step)
  2. parse_user_reply(step, text, collected)  # reply_parser.py — телефон, имя, skip...
  3. _record_turn(user) + persist_voice_turn_attachments
  4. apply_user_reply(step, collected, parsed)  # dialogue.py
       → DialogueTurnResult { collected, next_step, done }
  5. sync_intake_slots_from_transcript(...)     # подстраховка полей из истории
  6. если result.done:
       → _prepare_session_confirmation
            → preview_intake_pipeline(transcript, collected)
            → session.status = "pending_confirm"
            ← done=true, intake_preview
     иначе:
       → get_bot_message(next_step)
       → _record_turn(bot)
       ← bot_message, step=next_step
```

**Почему `sync_intake_slots_from_transcript` и в пошаговом сценарии:** даже при пошаговом сценарии транскрипт может содержать данные, которые парсер шага не поймал; для voice-канала поля дополняются из полного диалога.

---

#### Цепочка E: ИИ-чат — ответ языковой модели (ollama / openai)

```text
reply_to_voice_session
  → _reply_with_llm  [async]

  1. _record_turn(user) + вложения + encode_image_attachments (изображения)
  2. _build_transcript / format_transcript
  3. sync_intake_slots_from_transcript(runtime, transcript, collected)
       ├─ LLM: _request_slot_extraction → JSON полей
       └─ fallback: local_slot_sync.sync_intake_slots_locally
  4. advance_llm_intake(collected, user_message)   # intake_flow.py
       # фазы: required → ask_optional_offer → collecting_optional → done
  5. should_send_optional_offer_prompt? → optional_offer_prompt (шаблон)
  6. intake_ready_for_preview?
       → prepare_review_message
       → _prepare_session_confirmation → preview_intake_pipeline
       ← pending_confirm + intake_preview  (окно предпросмотра в клиенте автоматически)
  7. иначе request_llm_chat_turn(runtime, collected, chat_turns)
       → build_dialogue_system_prompt + format_phase_instructions
       → HTTP POST /v1/chat/completions (ollama или openai_base_url)
       → _record_turn(bot)
```

**При сбое языковой модели** (`DIALOGUE_LLM_ERRORS`) и `AI_FALLBACK_TO_RULE_BASED=true`:

```text
_reply_with_rules_fallback → apply_user_reply / get_bot_message  (как цепочка D)
```

---

#### Цепочка F: подтверждение чата → заявка в БД

**Триггер:** специалист подтверждает предпросмотр в окне (`confirm`).

```text
useAiChatSession.confirm(files?)
  → POST /api/v1/ai-chat/sessions/{id}/confirm  (multipart)

ai_chat/service.py :: confirm_voice_session  [async]
  → _finalize_session
       → intake_slots_only(collected)          # убрать мета-ключи и эхо optional
       → run_intake_pipeline(IntakeInput(channel="voice", raw_text=transcript, ...))
            → save_intake_request             # INSERT intake_requests
       → _copy_voice_attachments_to_intake    # копия файлов из turns в заявку
       → persist_intake_attachments            # новые файлы из окна предпросмотра
       → _record_turn(bot, confirmation_message)
       → session.status = "completed"
  ← VoiceSessionConfirmResponse { intake_request }
```

**Почему два этапа (предпросмотр + подтверждение):** предпросмотр — только анализ; подтверждение — необратимая запись в БД. Специалист может закрыть окно предпросмотра (`dismiss-preview`) и продолжить диалог.

---

#### Цепочка G: `intake.pipeline` изнутри

Общая для **текстовой формы**, **подтверждение чата** и **предпросмотр чата**:

```text
preview_intake_pipeline / run_intake_pipeline
  1. analyzer = get_analyzer(get_runtime_settings())
  2. normalized_text = _normalize_text(intake_input)
       # voice: склеивает issue_description, customer_name, contact
       # text: raw_text как есть
  3. analysis = analyzer(normalized_text, collected)
       factory → rule_based | build_ollama_analyzer | build_openai_analyzer
       при ошибке LLM + fallback → analyze_rule_based
  4. preview: return IntakePreview
     run:    save_intake_request(IntakeRequest(...))
```

---

#### Цепочка H: настройки AI («Настройки»)

```text
SettingsView → useSettings.save()
  → PATCH /api/v1/settings

settings/service.py :: update_settings
  → валидация (URL openai_base_url, доступность ollama)
  → upsert_setting в app_settings
  → sync_ollama_runtime (pull / keep_alive) при смене поставщика

Любой анализ позже:
  get_runtime_settings()  # merge .env + app_settings
  → get_analyzer(runtime)
```

| Ключ в БД | Перекрывает `.env`? |
| --------- | ------------------- |
| `ai.provider` | да |
| `ai.fallback_to_rule_based` | да |
| `ai.openai_api_key` | да |
| `ai.openai_model` | да |
| `ai.openai_base_url` | да |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | нет (только env) |

---

#### Цепочка I: клиент — состояние чата (для каждой сессии)

`useAiChatSession` хранит **отдельное состояние на каждую сессию** в `Map<sessionId, SessionState>`:

| Поле `SessionState` | Назначение |
| ------------------- | ---------- |
| `turns` | Сообщения для интерфейса (со стабильным `turn.id` для анимаций) |
| `status` | `active` / `pending_confirm` / `completed` |
| `preview` | `IntakePreview` из ответа, когда `done=true` |
| `replying` | Индикатор набора **только для этой сессии** |
| `inflightTickets` | Счётчик запросов — ответ применяется только к «своей» сессии |

```text
sendMessage()
  → optimistic: turns += user message
  → replyToAiChatSession(...)
  → если ответ для другой сессии (пользователь переключил чат) — обновить Map, не трогая активный UI
  → если response.done && intake_preview → status=pending_confirm, открыть окно предпросмотра
  → waitForLocalAgentTyping(step)  # только для rule_based шагов ask_*
```

**Форматирование краткое содержание в списке заявок:** `utils/requestSummary.ts :: formatRequestSummary` — приоритет `details.issue_description`, иначе разбор шаблона EN/RU из сервер.

---

## 8. Ядро (`core`)

### `core/config.py` — класс `Settings`

| Поле | Источник | Назначение |
| ---- | -------- | ---------- |
| `database_url` | `.env` | Строка подключения PostgreSQL |
| `docs_enabled` | `.env` | Показывать ли `/docs` |
| `log_level` | `.env` | Уровень логирования |
| `cors_origins` | `.env` | Список origin через запятую |
| `ai_provider` | `.env` | Значение по умолчанию для AI |
| `ai_fallback_to_rule_based` | `.env` | Откат на rule_based при сбое языковой модели |
| `ollama_base_url` | `.env` | Базовый URL Ollama |
| `ollama_model` | `.env` | Имя модели |
| `openai_api_key` | `.env` | Ключ OpenAI (может перекрыться БД) |
| `openai_base_url` | `.env` | Базовый URL OpenAI-совместимого API |
| `openai_model` | `.env` | Модель OpenAI |
| `upload_dir` | код / env | Каталог файлов (`data/uploads`) |
| `max_upload_bytes` | код | Лимит размера файла (10 МБ) |

**Свойства:**

- `cors_origin_list` — разбивает `cors_origins` в список.
- `upload_path` — `Path`, создаёт каталог при обращении.

Глобальный объект: `settings = Settings()`.

### `core/db.py`

| Имя | Тип | Назначение |
| --- | --- | ---------- |
| `engine` | SQLAlchemy Engine | Пул соединений, `pool_pre_ping=True` |
| `SessionFactory` | sessionmaker | Фабрика сессий |
| `_session_ctx` | ContextVar[Session \| None] | Сессия текущего запроса |

**Функции:**

- `get_session()` — вернуть сессию из ContextVar; иначе `RuntimeError`.
- `session_scope()` — контекстный менеджер: создать сессию, `set` в ContextVar, `yield`, `commit` или `rollback`, `close`, `reset`.
- `ping_database()` — `SELECT 1` через текущую сессию (для `/ready`).
- `check_database()` — проверка без промежуточного слоя (кэш `@lru_cache`).

### `core/db_middleware.py`

- `_LIVENESS_PATH = "/api/v1/health"` — путь без БД.
- `db_session_middleware(request, call_next)` — асинхронный-обёртка Starlette: для health пропускает; иначе `with session_scope(): return await call_next(request)`.

### `core/models.py`

- `Base` — декларативная база SQLAlchemy для всех ORM-моделей.

### `core/migrate.py`

- `run_migrations()` — вызывается в `lifespan` при старте приложения (Alembic `upgrade head`).

### `core/logging.py`

- `configure_logging()` — настройка уровня логов из `settings.log_level`.

### `main.py`

- `lifespan` — логи, миграции, при остановке `engine.dispose()`.
- `create_app()` — FastAPI, промежуточный слой, подключение роутеров с префиксом `/api/v1`.
- `app = create_app()` — объект для uvicorn.

---

## 9. Модуль `intake`

Единая точка сборки результата и хранения заявок.

### `intake/types.py`

| Имя | Описание |
| --- | -------- |
| `CollectedSlots` | `dict[str, str]` — собранные поля формы/чата |
| `IntakeMetadata` | TypedDict: `voice_session_id` |
| `IntakeDetails` | TypedDict полей детализации заявки |
| `SourcePayload` | TypedDict: `raw_text`, `collected`, `metadata` |
| `require_intake_details` / `require_source_payload` | Валидаторы для Pydantic |
| `empty_*` | Фабрики пустых словарей |

### `intake/schemas.py`

| Тип | Назначение |
| --- | ---------- |
| `IntakeInput` | Вход конвейера: канал, сырой текст, поля, метаданные |
| `IntakePreview` | Превью без сохранения |
| `IntakeResult` | Полный контракт результата |
| `IntakeRequestListItem` | Элемент списка (+ `attachment_count`) |
| `IntakeRequestDetail` | Карточка заявки + реплики чата + вложения |
| `IntakeAttachmentRead` | объект API вложения для API |
| `VoiceTurnRead` | Реплика в карточке заявки |

Литералы: `Channel = "text" \| "voice"`, `RequestStatus = "open" \| "completed"`, `VoiceRole = "bot" \| "user"`.

### `intake/pipeline.py`

| Функция | Назначение |
| ------- | ---------- |
| `preview_intake_pipeline(intake_input, analyzer=None)` | Анализ без INSERT |
| `run_intake_pipeline(intake_input, analyzer=None)` | Анализ + `save_intake_request` |
| `_normalize_text` | Для `voice` собирает текст из полей `issue_description`, `customer_name`, `contact` |
| `_build_source_payload` | Сохраняет исходные данные в JSONB |
| `_parse_voice_session_id` | UUID сессии из metadata |

**Внутренняя цепочка (одинакова для предпросмотр и run):**

Схема ядра конвейера — минимум шагов между входом `IntakeInput` и результатом. Подробные вызовы анализатора — [цепочка G](#цепочка-g-intakepipeline-изнутри).

```text
IntakeInput
  → _normalize_text()           # подготовка текста для анализатора
  → get_analyzer(runtime)()     # AnalysisResult
  → preview: IntakePreview
  → run:    IntakeRequest ORM → save_intake_request → flush
```

**Кто вызывает конвейер:**

| Вызывающий | Функция конвейер | Канал |
| ---------- | ---------------- | ----- |
| `text_channel/service.py` | предпросмотр / run | `text` |
| `ai_chat/service.py :: _prepare_session_confirmation` | предпросмотр | `voice` |
| `ai_chat/service.py :: _finalize_session` | run | `voice` |

Поток: `get_analyzer(get_runtime_settings())` → `analyzer_fn(text, collected)` → `AnalysisResult` → ORM `IntakeRequest`.

### `intake/models.py` — `IntakeRequest`

Таблица `intake_requests`. Поля: `id`, `channel`, `request_type`, `summary`, `details` (JSONB), `needs_human`, `source_payload`, `analysis_provider`, `status`, `voice_session_id` (внешний ключ), `created_at`, `updated_at`. Связи: `voice_session`, `attachments`.

### `intake/repository.py`

| Функция | Назначение |
| ------- | ---------- |
| `save_intake_request` | `add` + `flush` |
| `get_intake_request` | По id |
| `get_intake_request_detail` | С подгрузкой реплики и вложений |
| `list_intake_requests` | Фильтры channel, needs_human, пагинация |
| `list_intake_request_items` | Список объект API + подсчёт вложений |
| `to_intake_request_detail` | ORM → Pydantic |
| `update_intake_request_status` | PATCH статуса |
| `delete_intake_request` | Удаление |

### `intake/router.py`

- `GET /requests` — список (query: `channel`, `needs_human`, `limit`, `offset`).
- `GET /requests/{id}` — деталь.
- `PATCH /requests/{id}` — статус (`open` / `completed`).
- `DELETE /requests/{id}` — 204 только для `status=completed`, иначе 409.

### `intake/locale.py`

| Функция | Назначение |
| ------- | ---------- |
| `LOCALE_KEY = "__locale"` | Ключ в `collected_data` |
| `resolve_analysis_locale(collected, *texts)` | `ru` / `en` по полю или кириллице в тексте |
| `with_locale(collected, locale)` | Добавить locale в поля |

### `intake/attachments.py`

| Функция | Назначение |
| ------- | ---------- |
| `save_upload_file` | Запись чанками на диск, проверка `max_upload_bytes` |
| `persist_intake_attachments` | Сохранить файлы заявки |
| `build_attachment_read` | Единый объект API вложения |
| `attachment_download_path` / `chat_attachment_download_path` | URL для API |

### `intake/attachment_models.py` — `IntakeAttachment`

Метаданные файла заявки: `stored_filename` на диске, `original_filename` для пользователя.

### `intake/attachment_router.py`

- `GET /attachments/{id}` — скачать файл заявки.
- `GET /chat-attachments/{id}` — скачать файл из реплики чата.

---

## 10. Модуль `text_channel`

HTTP-адаптер ручной формы. Диаграмма потока — [§2.3](#23-поток-текстовой-формы). Цепочки A–B — [§7.1](#71-сквозные-цепочки-вызовов).

```text
router (multipart Depends)
  → validation.parse_text_intake_form   # 422 если нет обязательных полей
  → service.preview_text_intake | create_text_intake
       → payload.build_text_collected / build_text_raw
       → intake.pipeline
       → [create only] persist_intake_attachments
```

### `text_channel/payload.py`

- `TextIntakeFields` — dataclass полей формы.
- Методы: `to_collected()`, `to_raw_payload()`, `has_structured_input()`, `has_required_structured()`.
- `build_text_collected`, `build_text_raw` — сбор полей и текста для анализа.

### `text_channel/validation.py`

- `parse_text_intake_form(fields, uploads, locale)` — валидация обязательных полей, сбор payload; HTTP 422 при ошибках.

### `text_channel/router.py`

- `ParsedTextIntake` — dataclass после разбора составной запрос.
- `_parse_text_intake_form` — FastAPI `Depends`: все поля `Form` + `File`.
- `POST /intake/text/preview`, `POST /intake/text`.

### `text_channel/service.py`

- `preview_text_intake` → `preview_intake_pipeline(IntakeInput(channel="text", ...))`.
- `create_text_intake` → `run_intake_pipeline` + `persist_intake_attachments`.

---

## 11. Модуль `ai_chat`

Сценарий приёма обращения **техническим специалистом** (оформляет заявку по клиенту). Диаграммы: [§2.4](#24-поток-ии-чата), [§2.5](#25-состояния-сессии-чата), [§2.11](#211-два-слоя-ии-чата-и-анализа). Пошаговые цепочки: [§7.1](#71-сквозные-цепочки-вызовов).

### Карта файлов модуля

| Файл | Слой | Ответственность |
| ---- | ---- | --------------- |
| `router.py` | HTTP | Маршруты, составной запрос, `X-Client-Key`, маппинг исключений → 404/409/422 |
| `service.py` | Оркестрация | Жизненный цикл сессии, выбор: пошаговый сценарий или языковая модель, предпросмотр/подтверждение |
| `dialogue.py` | Домен (чистый) | пошаговый сценарий rule_based: шаги, поля, `apply_user_reply` |
| `llm_dialogue.py` | Домен + HTTP | реплики языковой модели, извлечение полей, вложения с распознаванием изображений |
| `intake_flow.py` | Домен (чистый) | Фазы контрольного списка для модели: required → optional offer → optional fields |
| `intake_checklist.py` | Домен (чистый) | Список полей, `intake_slots_only`, missing_required/optional |
| `local_slot_sync.py` | Домен (чистый) | Локальный разбор транскрипта без языковой модели (откат / rule_based sync) |
| `reply_parser.py` | Домен (чистый) | Парсинг ответа по шагу: имя, телефон, да/нет optional |
| `prompts.py` | Контент | Шаблоны RU/EN, system prompt helpers |
| `session_locale.py` | Домен (чистый) | `__locale` в collected_data |
| `repository.py` | БД | создание, чтение, обновление, удаление `voice_sessions`, `voice_turns` |
| `attachments.py` | ввод-вывод | Сохранение файлов реплики |
| `models.py` | ORM | Таблицы сессий и реплики |

**Зависимости:** `service.py` → `dialogue` / `llm_dialogue` / `intake.pipeline` / `repository`. Обратных зависимостей нет.

### Два режима диалога

**Зачем:** показать развилку в `reply_to_voice_session` — один HTTP-маршрут API, но внутри либо пошаговый сценарий (`dialogue.py`), либо языковая модель (`llm_dialogue.py`), либо откат на пошаговый сценарий при сбое модели.

**Что на схеме:** условие `uses_llm_chat` / `is_llm_intake_mode`; при ошибке модели и включённом откате — ветка `_reply_with_rules_fallback`.

```mermaid
flowchart TD
    START["reply_to_voice_session"]
    CHECK{"uses_llm_chat(runtime)<br/>или is_llm_intake_mode?"}
    FSM["ветка пошагового сценария<br/>dialogue + reply_parser"]
    LLM["_reply_with_llm<br/>llm_dialogue + intake_flow"]
    FB["_reply_with_rules_fallback"]

    START --> CHECK
    CHECK -->|нет| FSM
    CHECK -->|да| LLM
    LLM -->|сбой модели + откат| FB
    FB --> FSM
```

| `RuntimeSettings.ai_provider` | Создание сессии | Каждый ответ |
| ----------------------------- | --------------- | ------------ |
| `rule_based` | пошаговый сценарий, `ask_name` | `apply_user_reply` |
| `ollama` / `openai` | приветствие от модели, `current_step=llm` | `request_llm_chat_turn` + `advance_llm_intake` |

### Контрольный список полей (общий для пошагового сценария и языковой модели)

**Обязательные** (`intake_checklist.REQUIRED_INTAKE_SLOTS`):

1. `customer_name` — имя клиента  
2. `contact` — телефон или email  
3. `issue_description` — суть проблемы  
4. `callback_time` — когда перезвонить  

**Необязательные** (после явного согласия специалиста): компания, город, способ связи, продукт, срочность, когда началась проблема, ID аккаунта.

**Мета-ключи** в `collected_data` (не попадают в заявку): `__locale`, `intake_chat_mode`, `intake_progress_step`, `intake_optional_status`, `intake_optional_round`. Удаляются через `intake_slots_only()` перед подтверждением.

### `ai_chat/steps.py`

- `DialogueStep` — литерал имён шагов (`ask_name`, `llm`, `collecting_optional`, `done`, …).

### `ai_chat/dialogue.py` — конечный автомат (без БД)

| Константа | Шаги |
| --------- | ---- |
| `REQUIRED_STEPS` | имя → контакт → проблема → время обратного звонка |
| `OPTIONAL_STEPS` | компания, город, способ связи, продукт, срочность, … |
| `_SLOT_BY_STEP` | соответствие шага полю в `CollectedSlots` |

| Функция | Назначение |
| ------- | ---------- |
| `dialogue_slots` | Оставить только поля диалога |
| `parse_active_step` | Проверить имя шага |
| `resolve_rule_step` | Следующий незаполненный шаг по полям |
| `get_bot_message` | Текст вопроса бота (из `prompts.py`) |
| `apply_user_reply` | Обработать ответ → `DialogueTurnResult` (следующий шаг, `done`) |

Класс `DialogueTurnResult`: `collected`, `next_step`, `done`.

### `ai_chat/intake_flow.py` — фазы режима языковой модели

Управляет **прогрессом контрольного списка**, когда диалог ведётся языковой моделью.

**Зачем схема:** языковая модель не «угадывает» конец диалога сам — фазы (`required` → предложение optional → сбор optional → предпросмотр) заданы кодом. Сверяйте с ней поведение «почему ещё не открылось окно предпросмотра».

```text
[required fields incomplete]
  → resolve_rule_step / ask по missing

[all required complete, optional not asked]
  → intake_progress_step = ask_optional_offer

[специалист: да]
  → intake_optional_status = accepted, collecting_optional

[специалист: нет]
  → intake_optional_status = declined → ready for preview

[optional accepted, ≥1 round]
  → intake_ready_for_preview → автоматический предпросмотр
```

| Функция | Когда вызывается |
| ------- | ---------------- |
| `advance_llm_intake` | После каждого user message в режиме языковой модели |
| `intake_ready_for_preview` | Перед `_prepare_session_confirmation` |
| `should_send_optional_offer_prompt` | Нужен шаблонный вопрос «да/нет» вместо ответа модели |
| `format_phase_instructions` | В system prompt для языковой модели — что спрашивать сейчас |

### `ai_chat/llm_dialogue.py`

| Функция | Назначение |
| ------- | ---------- |
| `uses_llm_chat(runtime)` | `provider in (ollama, openai)` |
| `request_llm_chat_turn` | Реплика бота: system + история + phase instructions |
| `sync_intake_slots_from_transcript` | Обновить поля из транскрипта (извлечение моделью или локальная синхронизация) |
| `build_turns_from_transcript` | Формат сообщений для API (включая картинки) |
| `encode_image_attachments` | Base64 для моделей с распознаванием изображений |

HTTP: `{ollama_base_url | openai_base_url}/v1/chat/completions`. Ответ чата — **свободный текст**; структурированные поля — отдельный JSON-запрос в `_request_slot_extraction`.

### `ai_chat/local_slot_sync.py`

Последовательное сопоставление реплик специалиста шагам контрольного списка полей по порядку сообщений. Регрессионно важно: **не копирует** `customer_name` в optional-поля (см. тест `test_sync_does_not_copy_name_into_optional_fields`).

### `ai_chat/prompts.py`

Шаблоны фраз бота RU/EN, `parse_locale`, определение темы (`billing`, `support`, …), `prepare_review_message`, `confirmation_message`, `optional_offer_prompt`.

Контекст ролей: **специалист** пишет в чат, **помощник** (бот) задаёт вопросы о **клиенте**.

### `ai_chat/reply_parser.py`

Разбор ответа пользователя по шагу: телефон, email, «пропустить» для optional, `parse_optional_offer_reply` (accept / decline / unknown), `wants_finish_intake`.

### `ai_chat/session_locale.py`

- `session_locale(collected)` — locale чата из `__locale` или `resolve_analysis_locale`.
- `with_session_locale` — записать locale в поля.

### `ai_chat/service.py` — оркестрация

| Функция | Назначение |
| ------- | ---------- |
| `create_voice_session` | Новая сессия, первый вопрос (пошаговый сценарий или языковая модель) |
| `reply_to_voice_session` | Ответ + файлы → пошаговый сценарий / языковая модель / предпросмотр |
| `confirm_voice_session` | Финализация → `run_intake_pipeline`, копирование вложений |
| `dismiss_voice_session_preview` | Вернуть `active` из `pending_confirm` |
| `get_voice_session_detail` | Состояние + история + live предпросмотр |
| `list_voice_sessions` | По `client_key` |
| `remove_voice_session` | Удаление своей сессии |

**Приватные помощники:**

| Функция | Назначение |
| ------- | ---------- |
| `_prepare_session_confirmation` | `preview_intake_pipeline` + `status=pending_confirm` |
| `_finalize_session` | `run_intake_pipeline` + attachments + `completed` |
| `_record_turn` | INSERT в `voice_turns` |
| `_build_transcript` | `Specialist:` / `Assistant:` для конвейер |
| `_create_llm_voice_session` | Старт сессии с моделью |

Исключения → HTTP: `VoiceSessionNotFoundError` (404), `VoiceSessionPendingConfirmError` (409), `VoiceSessionNotReadyError` (422).

Статусы сессии: `active` → `pending_confirm` → `completed`.

### `ai_chat/models.py`

- `VoiceSession` — `status`, `current_step`, `collected_data` (JSONB), `client_key`, `intake_request_id`.
- `VoiceTurn` — `role`, `message`, `step_key`.
- `VoiceTurnAttachment` — файлы реплики.

### `ai_chat/router.py`

| Метод | Путь | Тело |
| ----- | ---- | ---- |
| POST | `/ai-chat/sessions` | query `locale`, header `X-Client-Key` (опц.) |
| GET | `/ai-chat/sessions` | query `client_key` |
| GET | `/ai-chat/sessions/{id}` | — |
| POST | `/ai-chat/sessions/{id}/reply` | составной запрос message + files |
| POST | `/ai-chat/sessions/{id}/confirm` | составной запрос files |
| POST | `/ai-chat/sessions/{id}/dismiss-preview` | — |
| DELETE | `/ai-chat/sessions/{id}` | header `X-Client-Key` |

---

## 12. Модуль `analysis`

Анализ текста заявки. Участвует **только** в `intake.pipeline` (предпросмотр/run), не в пошаговом сценарии. Исключение: `llm_dialogue.py` вызывает тот же HTTP API для **диалога** и **извлечения полей** — это отдельный контур от `get_analyzer`. Выбор поставщика анализа — [§2.6](#26-выбор-поставщика-анализа), цепочка G — [§7.1](#71-сквозные-цепочки-вызовов).

**Схема фабрики анализаторов** — что возвращает `get_analyzer()` в зависимости от `ai_provider`:

```text
get_analyzer(runtime)
  ├─ rule_based → analyze_rule_based(text, collected)
  ├─ ollama     → build_ollama_analyzer → request_chat_analysis
  └─ openai     → build_openai_analyzer → request_chat_analysis
        └─ при ошибке + fallback → analyze_rule_based
```

### `analysis/schemas.py`

- `AnalysisResult` — `request_type`, `summary`, `details`, `needs_human`, `provider`.
- `AnalyzerFn` — тип `Callable[[str, CollectedSlots], AnalysisResult]`.

### `analysis/rule_based.py`

| Функция | Назначение |
| ------- | ---------- |
| `analyze_rule_based` | Главная точка входа |
| `_classify_request_type` | Ключевые слова RU/EN → тип |
| `_extract_contact` / `_extract_customer_name` | Regex + поля |
| `_build_details` | Слияние полей и извлечённых полей |
| `_build_summary` | Шаблон краткое содержание на RU или EN |

### `analysis/llm.py`

- `SYSTEM_PROMPT` — инструкция модели (JSON на выходе).
- `build_user_prompt` — текст + `collected` в JSON.
- `request_chat_analysis` — HTTP POST к `/v1/chat/completions`.
- `parse_analysis_content` — валидация ответа; tolerant к `null` в детали и отсутствию `needs_human` (`sanitize_intake_details`).

### `analysis/ollama.py`

- `build_ollama_analyzer(runtime)` — замыкание, вызывающее `request_chat_analysis` с `runtime.ollama_base_url` и `ollama_model`.

### `analysis/openai_client.py`

- `build_openai_analyzer` — `request_chat_analysis` с `runtime.openai_base_url` и API-ключом (OpenAI-совместимые прокси).

### `analysis/factory.py`

- `get_analyzer(runtime)` — выбор основного анализатора и при необходимости `_with_fallback` на `analyze_rule_based`.

### `analysis/health.py`

- `check_ollama_available(base_url)` — доступен ли Ollama.

### `analysis/errors.py`

- `ANALYZER_ERRORS` — кортеж типов исключений для перехвата в откат.

---

## 13. Модуль `settings`

Настройки AI: значения по умолчанию из `.env`, переопределения в БД.

### `settings/models.py` — `AppSetting`

Таблица `app_settings`: ключ `key` (первичный ключ), значение `value` (JSONB).

### Ключи (`settings/runtime.py`)

| Ключ | Смысл |
| ---- | ----- |
| `ai.provider` | `rule_based` \| `ollama` \| `openai` |
| `ai.fallback_to_rule_based` | bool |
| `ai.openai_api_key` | секрет (перекрывает env) |
| `ai.openai_base_url` | базовый URL OpenAI-совместимого API |
| `ai.openai_model` | имя модели |

### `settings/runtime.py` — `RuntimeSettings`

`get_runtime_settings()` — слияние: если в БД есть значение, оно побеждает env (для поставщика модели, откат, openai_*); URL и модель Ollama — **только из env**.

### `settings/service.py`

| Функция | Назначение |
| ------- | ---------- |
| `get_settings_view` | Текущие настройки для интерфейса (без секрета целиком) |
| `update_settings` | PATCH → `upsert_setting` |
| `test_ai_analysis` | Пробный анализ текста |

### `settings/repository.py`

- `get_setting`, `upsert_setting`, `list_settings`.

### `settings/router.py`

- `GET /settings`, `PATCH /settings`, `POST /settings/test-ai`.

---

## 14. Модуль `health`

- `GET /health` — `{ "status": "ok" }`, без БД.
- `GET /ready` — ping PostgreSQL через `get_session()`.

---

## 15. Модель данных

**Зачем ER-диаграмма:** показать, какие сущности живут в PostgreSQL и как чат связан с заявкой. Нужна при миграциях, отладке внешний ключ и понимании, где лежат файлы (метаданные в БД, байты на диске).

**Что на схеме:** сессия чата (`voice_sessions`) → реплики и вложения реплик; после подтверждения — связь с `intake_requests` и её вложениями; отдельно ключ–значение `app_settings`.

```mermaid
erDiagram
    voice_sessions ||--o{ voice_turns : has
    voice_turns ||--o{ voice_turn_attachments : has
    voice_sessions ||--o| intake_requests : creates
    intake_requests ||--o{ intake_attachments : has

    voice_sessions {
        uuid id PK
        string status
        string current_step
        jsonb collected_data
        string client_key
        uuid intake_request_id FK
    }

    voice_turns {
        uuid id PK
        uuid session_id FK
        string role
        text message
        string step_key
    }

    voice_turn_attachments {
        uuid id PK
        uuid turn_id FK
        string stored_filename
        string original_filename
    }

    intake_requests {
        uuid id PK
        string channel
        string request_type
        text summary
        jsonb details
        bool needs_human
        jsonb source_payload
        string analysis_provider
        string status
        uuid voice_session_id FK
    }

    intake_attachments {
        uuid id PK
        uuid request_id FK
        string stored_filename
        string original_filename
    }

    app_settings {
        string key PK
        jsonb value
    }
```

Связи в упрощённом виде (то же, что на диаграмме выше, без полей):

```text
voice_sessions 1──* voice_turns 1──* voice_turn_attachments
       │
       │ (optional)
       ▼
intake_requests 1──* intake_attachments
       ▲
       │ voice_session_id (nullable FK)

app_settings (key-value)
```

| Таблица | Назначение |
| ------- | ---------- |
| `intake_requests` | Заявки |
| `intake_attachments` | Файлы заявок |
| `voice_sessions` | Сессии чата |
| `voice_turns` | Реплики |
| `voice_turn_attachments` | Файлы в репликах |
| `app_settings` | Настройки AI |

Миграции: `backend/migrations/versions/` (001 initial, 002 attachments, 003 status default, 004 реплика attachments).

---

## 16. Клиентская часть

Схема экранов и API-клиентов — [§2.8](#28-клиент--api--экраны). Цепочки вызовов интерфейса → API — [§7.1](#71-сквозные-цепочки-вызовов) (цепочки A–I).

### Слои клиента

**Зачем:** правило зависимостей Vue-приложения — экраны не ходят в API напрямую, бизнес-состояние в модули состояния, чистая логика в `utils/`.

**Что на схеме:** поток сверху вниз: страница → компонент → модуль состояния → `api/` → сервер.

```text
views/          ← экраны, роутинг, минимум логики
  → components/ ← разметка, события
       → composables/  ← модули состояния, вызовы API
            → api/     ← обёртки запросов
                 → backend /api/v1
utils/          ← чистые функции (без Vue), покрыты модульными тестами
types/          ← контракты API (зеркало Pydantic)
i18n/locales/   ← строки RU/EN
```

### Маршруты (`router/index.ts`)

| Путь | Компонент | Что загружает |
| ---- | --------- | ------------- |
| `/` | `RequestsListView` | Список заявок (`useRequests`) |
| `/intake` | `IntakeView` | Форма + чат (две панели) |
| `/intake/text`, `/intake/voice` | redirect → `/intake?mode=…` | Глубокие ссылки на вкладку |
| `/requests/:id` | `RequestDetailView` | Деталь + `formatRequestSummary` |
| `/settings` | `SettingsView` | поставщик ИИ, ключи, base URL |

### `api/client.ts`

- `API_BASE = "/api/v1"`.
- `apiFetch<T>` — HTTP-запрос с разбором ошибок FastAPI (`ApiError`).
- FormData — без принудительного `Content-Type` (boundary выставит браузер).

### `api/requests.ts`

| Функция | Сервер |
| ------- | ------- |
| `listRequests` | `GET /requests` |
| `getRequest` | `GET /requests/{id}` |
| `previewTextIntake` | `POST /intake/text/preview` |
| `createTextIntake` | `POST /intake/text` |
| `updateRequestStatus` | `PATCH /requests/{id}` |
| `deleteRequest` | `DELETE /requests/{id}` |

### `api/aiChat.ts`

| Функция | Сервер |
| ------- | ------- |
| `createAiChatSession` | `POST /ai-chat/sessions` |
| `listAiChatSessions` | `GET /ai-chat/sessions?client_key=…` |
| `getAiChatSession` | `GET /ai-chat/sessions/{id}` |
| `replyToAiChatSession` | `POST .../reply` (составной запрос) |
| `confirmAiChatSession` | `POST .../confirm` |
| `dismissAiChatPreview` | `POST .../dismiss-preview` |
| `deleteAiChatSession` | `DELETE .../sessions/{id}` |

### `composables/useAiChatSession.ts` — ядро чата

**Состояние:**

- `sessionId` — активная вкладка в сайдбаре.
- `sessionStates: Map<sessionId, SessionState>` — изолированные реплики/предпросмотр/replying на сессию.
- `inflightTickets` — защита от гонок при переключении чатов во время ответа модели.

**Основной поток:**

Как интерфейс чата вызывает API — зеркало цепочек сервера C, D/E и F. Состояние хранится **по сессии**, чтобы можно было переключать чаты во время долгого ответа модели.

```text
onMounted → refreshSessions() → loadSession(defaultId)

createNew()
  → pending-{uuid} в Map (оптимистичное обновление интерфейса)
  → createAiChatSession → заменить id на реальный session_id

sendMessage()
  → append user turn
  → replyToAiChatSession
  → merge bot turn / preview / done
  → waitForLocalAgentTyping (только ask_* шаги)

confirm()
  → confirmAiChatSession → окно результата → completed
```

**Поведение интерфейса:**

- Можно переключить чат, пока другой ждёт ответ — `replying` не блокирует весь экран.
- Окно предпросмотра открывается автоматически при `done=true` (кнопки «Оформить» нет).
- `pending-*` id до ответа `create` — мгновенный пустой чат без блокировки интерфейса.

### `composables/useAiChatClientKey.ts`

Генерирует и хранит UUID в `localStorage`. `X-Client-Key` передаётся при создании и удалении сессии; список сессий фильтруется по query `client_key`.

### `composables/useRequests.ts`

Загрузка списка заявок, периодический опрос, удаление. Краткое содержание в карточке через `formatRequestSummary(summary, t, details)`.

### `composables/useSettings.ts`

Чтение и PATCH настроек, `test-ai`, поля `openai_base_url`, статусы `ollama_available` / ошибки поставщика.

### `composables/useSpeechToText.ts`

Распознавание речи в браузере → текст в поле ввода чата (переключатель RU/EN в интерфейсе).

### Ключевые компоненты

| Компонент | Назначение |
| --------- | ---------- |
| `TextIntakePanel` | Ручная форма, окно предпросмотра, подтверждение create |
| `AiChat.vue` | Лента сообщений, compose, typing indicator |
| `AiChatIntakePanel.vue` | Сайдбар сессий + обёртка чата |
| `IntakeResultPanel` | предпросмотр и результат (форма и чат) |
| `RequestCard` / `RequestDetailView` | Список и деталь с локализованным кратким содержанием |
| `AttachmentPreviewModal` | Превью изображений |
| `IntakeDraftAttachments` | Чипы файлов перед отправкой |

### Утилиты (`utils/`)

| Файл | Назначение |
| ---- | ---------- |
| `requestSummary.ts` | Локализованное краткое содержание из `details` или шаблона с сервера |
| `typingDelay.ts` | Минимальная задержка typing indicator в режиме пошагового сценария |
| `fileExtension.ts` | Бейдж расширения файла |
| `intakeFields.ts` | Секции полей заявки для детальной карточки |
| `spokenPhone.ts` | Нормализация продиктованного телефона |

### Типы (`types/intake.ts`, `types/aiChat.ts`, `types/settings.ts`)

Зеркалят Pydantic-схемы сервер. `ChatTurn.id` — стабильный ключ для CSS-анимаций пузырей.

---

## 17. HTTP API

Полный перечень — в OpenAPI (`/docs`). Кратко по группам:

| Группа | Префикс | Content-Type |
| ------ | ------- | ------------ |
| Система | `/health`, `/ready` | JSON |
| Заявки | `/requests` | JSON |
| Текст | `/intake/text*` | **составной запрос/form-data** |
| Чат | `/ai-chat/sessions*` | JSON + составной запрос для ответа и подтверждения |
| Вложения | `/attachments`, `/chat-attachments` | бинарный ответ |
| Настройки | `/settings`, `/settings/test-ai` | JSON |

Маршруты чата, используемые интерфейсом: `POST /sessions`, `GET /sessions?client_key=`, `GET /sessions/{id}`, `POST …/reply`, `POST …/dismiss-preview`, `POST …/confirm`, `DELETE /sessions/{id}`.

---

## 18. Настройки и переменные окружения

См. `.env.example` и таблицу в [README.md](../README.md#переменные-окружения).

### Приоритет настроек AI

**Зачем:** объяснить, почему смена поставщика модели в интерфейсе перекрывает `.env`, а `OLLAMA_BASE_URL` — нет. Нужно при «в .env одно, в «Настройки» другое».

**Что на схеме:** два источника сливаются в `RuntimeSettings`; из него читают и `analysis.factory`, и экран «Настройки».

```mermaid
flowchart TD
    ENV[".env / core.config.Settings<br/>значения по умолчанию"]
    DB["app_settings в PostgreSQL<br/>переопределения из интерфейса"]
    RT["RuntimeSettings<br/>get_runtime_settings()"]

    ENV --> RT
    DB -->|provider, fallback, openai_*| RT
    ENV -->|ollama_base_url, ollama_model<br/>всегда из env| RT

    RT --> FACT["analysis.factory"]
    RT --> UI["экран «Настройки»"]

    classDef env fill:#64748B,color:#fff
    classDef db fill:#059669,color:#fff
    classDef runtime fill:#0891B2,color:#fff

    class ENV env
    class DB db
    class RT,FACT,UI runtime
```

Приоритет для AI:

1. Значения в таблице `app_settings` (если заданы через интерфейс).
2. Переменные `.env` / `Settings` в `core/config.py`.

Ollama URL и модель по умолчанию — **только из env** (не хранятся в `app_settings`).

---

## 19. Разработка

```bash
mise trust && mise install
mise run dev       # foreground
mise run up        # фон
mise run down
mise run lint
mise run test
```

Локально сервер без Docker: нужен PostgreSQL и `DATABASE_URL` на localhost.

---

## 20. Тестирование и непрерывная интеграция

- `backend/tests/unit/` — конвейер, dialogue, rule_based, payload без БД. Новые кейсы — через `pytest.mark.parametrize` по классам эквивалентности (валидный / невалидный / граница).
- `backend/tests/integration/` — с TestClient; часть тестов пропуск без Docker/БД.
- `frontend/src/**/*.test.ts` — модульные тесты клиента (vitest) для чистых утилит (`requestSummary`, `fileExtension`, `typingDelay`, …). Приоритет P0: happy path, пустой ввод, границы; P1: enum-поля и локализация.
- Текущие счётчики: **120 passed** на сервере (13 интеграционных пропущено), **37 passed** в клиенте (модульные тесты).
- непрерывная интеграция: `.github/workflows/ci.yml` — параллельно `pre-commit`, backend (`mypy`, `pytest` с PostgreSQL), frontend (`typecheck`, vitest, build), `docker compose build`.

---

## 21. Точки расширения

| Задача | Где менять |
| ------ | ---------- |
| Новый шаг чата | `ai_chat/steps.py`, `dialogue.py`, `prompts.py`, `reply_parser.py` |
| Новый тип заявки | `rule_based._TYPE_RULES`, промпт языковой модели |
| Новый поставщик ИИ | `analysis/new_provider.py`, `factory.py`, `settings/schemas.py` |
| Новый канал входа | новый модуль `*_channel/` → `intake.pipeline` |
| Поле в результате | `IntakeDetails`, миграция при необходимости |

---

## 22. Решение проблем

| Симптом | Причина | Действие |
| ------- | ------- | -------- |
| `env file .env not found` | Нет `.env` | `mise run dev` или `cp .env.example .env` |
| WARN переменные not set | Compose без `.env` | то же |
| `ollama is not available` | Контейнер не запущен | `mise run up` / проверить `docker compose ps ollama` |
| Анализ на EN при RU интерфейсе | промпт модели v1 | Использовать `rule_based` или доработать `llm.py` |
| 502 при анализе | языковая модель недоступна, откат выключен | `AI_FALLBACK_TO_RULE_BASED=true` |
| `DB session is not open` | Вызов `get_session()` вне промежуточного слоя | Обернуть в `session_scope()` |
| Файл слишком большой | `max_upload_bytes` | Уменьшить файл или поднять лимит в config |

---

*Документ актуален для ветки develop (релиз 1.0.0 + не выпущено: чат с языковой моделью, состояние по сессиям в интерфейсе, openai_base_url, модульные тесты клиента).*
