<div align="center">

<div align="center">
  <img src="frontend/public/favicon.svg" alt="Omnichannel Intake Agent" width="96" height="96">
  <h1><b>Omnichannel Intake Agent</b></h1>
  <p>
    <strong>Приём и первичная обработка обращений из двух каналов</strong><br>
  </p>
  <p>
    <a href="CHANGELOG.md"><img alt="Version" src="https://img.shields.io/badge/version-1.0.0-111827?style=flat-square"></a>
    <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white"></a>
    <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white"></a>
    <a href="https://vuejs.org/"><img alt="Vue" src="https://img.shields.io/badge/Vue-3.5-4FC08D?style=flat-square&logo=vuedotjs&logoColor=white"></a>
    <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-16A34A?style=flat-square"></a>
  </p>
</div>

<p>
  <a href="#быстрый-старт">Быстрый старт</a>
  ·
  <a href="#архитектура">Архитектура</a>
  ·
  <a href="#api">API</a>
  ·
  <a href="CHANGELOG.md">Changelog</a>
  ·
  <a href="docs/DEVELOPERS.md">Developers</a>
  ·
  <a href=".github/workflows/ci.yml">CI</a>
</p>

</div>

---

<table>
  <tr>
    <td><strong>Назначение</strong></td>
    <td>Единая система приёма обращений: ручная форма и ИИ-чат сходятся в один pipeline и возвращают структурированный результат.</td>
  </tr>
  <tr>
    <td><strong>Формат</strong></td>
    <td>Модульный монолит: Vue SPA + FastAPI, один <code>docker-compose.yml</code>, Ollama в базовом стеке.</td>
  </tr>
  <tr>
    <td><strong>Акцент</strong></td>
    <td>Работает без API-ключей (<code>rule_based</code>), полный UI для демо; Ollama/OpenAI в Settings — для ИИ-чата и анализа заявок.</td>
  </tr>
</table>

## Оглавление

<table>
  <tr>
    <td width="33%">
      <strong>Старт</strong><br>
      <a href="#быстрый-старт">Быстрый старт</a><br>
      <a href="#запуск">Запуск</a><br>
      <a href="#режимы">Режимы</a><br>
      <a href="#переменные-окружения">Переменные окружения</a><br>
      <a href="#качество-кода">Качество кода</a>
    </td>
    <td width="33%">
      <strong>Система</strong><br>
      <a href="#стек">Стек</a><br>
      <a href="#архитектура">Архитектура</a><br>
      <a href="#api">API</a><br>
      <a href="#возможности">Возможности</a>
    </td>
    <td width="33%">
      <strong>Ops</strong><br>
      <a href="#ai-и-диалог">AI и диалог</a><br>
      <a href="#тесты">Тесты</a><br>
      <a href="#документация">Документация</a><br>
      <a href="docs/DEVELOPERS.md">Developers</a>
    </td>
  </tr>
</table>

---

## Быстрый старт

```bash
mise trust
mise install
mise run dev     # создаёт .env при необходимости, Docker foreground
mise run test
```

<table>
  <tr>
    <td><strong>Приложение</strong></td>
    <td><a href="http://localhost">http://localhost</a></td>
  </tr>
  <tr>
    <td><strong>Health</strong></td>
    <td><a href="http://localhost/api/v1/health">http://localhost/api/v1/health</a></td>
  </tr>
  <tr>
    <td><strong>Ready</strong></td>
    <td><a href="http://localhost/api/v1/ready">http://localhost/api/v1/ready</a></td>
  </tr>
  <tr>
    <td><strong>Swagger</strong></td>
    <td><a href="http://localhost/docs">http://localhost/docs</a> (если <code>DOCS_ENABLED=true</code>)</td>
  </tr>
</table>

## Интерфейс

Ниже — ключевые экраны приложения. Скриншоты помогают быстро понять, как выглядит ручная форма, ИИ-чат, список заявок, детальная карточка и экран настроек.

<table>
  <tr>
    <td width="50%"><strong>Главная / список заявок</strong></td>
    <td width="50%"><strong>Создание заявки через форму</strong></td>
  </tr>
  <tr>
    <td><img src="docs/content/requests.svg" alt="Список заявок" width="100%"></td>
    <td><img src="docs/content/new-request-manual-form.svg" alt="Создание заявки через ручную форму" width="100%"></td>
  </tr>
  <tr>
    <td width="50%"><strong>Создание заявки через ИИ-чат</strong></td>
    <td width="50%"><strong>Детальная карточка заявки</strong></td>
  </tr>
  <tr>
    <td><img src="docs/content/new-request-ai-chat.svg" alt="Создание заявки через ИИ-чат" width="100%"></td>
    <td><img src="docs/content/request-detail.svg" alt="Детальная карточка заявки" width="100%"></td>
  </tr>
</table>

<p align="center">
  <img src="docs/content/settings.svg" alt="Экран настроек AI" width="82%">
</p>

---

## Запуск

**Нужно:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Compose V2), [mise](https://mise.jdx.dev/getting-started.html).

### Кроссплатформенность (Linux, macOS, Windows)

Проект не привязан к Linux на хосте: все сервисы в Docker-контейнерах (Linux внутри образов).

| ОС | Рекомендации |
| -- | ------------ |
| **Linux** | Docker Engine + Compose; нативно |
| **macOS** | Docker Desktop; Apple Silicon поддерживается |
| **Windows** | Docker Desktop + **WSL2** (рекомендуется для производительности и путей к volume) |

Команды mise: `dev`, `up`, `down`, `lint`, `test`. Скрипт `scripts/setup_env.py` вызывается автоматически из `dev`/`up`/`lint`/`test` (создаёт `.env` из `.env.example`, если файла нет).

Без mise — те же `docker compose` команды из таблиц ниже. Lint/test: `uv` и `npm` работают на всех трёх ОС.

### Docker

Один файл `docker-compose.yml` — и для разработки, и для продакшена.

```bash
mise run dev        # foreground
mise run up         # фоновый режим
mise run down       # остановить стек
```

После правок кода пересоберите образы: `docker compose up --build`. Для быстрой итерации удобнее локальный backend/frontend (см. ниже).

На продакшене отредактируйте `.env`: сильный `POSTGRES_PASSWORD`, `DOCS_ENABLED=false`, `CORS_ORIGINS` с вашим доменом, затем `mise run up`.

Сервисы в Compose:

| Сервис | Назначение |
| ------ | ---------- |
| `postgres` | PostgreSQL 16 |
| `backend` | FastAPI |
| `frontend` | Vue SPA |
| `nginx` | прокси, порт **80** (`HTTP_PORT`) |
| `ollama` | API локальной LLM (модель в RAM — через веб-настройки) |

Все сервисы с `restart: unless-stopped` — подходят для продакшена.

### Локальные зависимости (без Docker)

```bash
uv sync --directory backend --all-groups
npm --prefix frontend ci
```

---

## Режимы

**Веб-настройки** (экран «Параметры») управляют моделью в RAM:

| Действие в UI | Что происходит |
| ------------- | -------------- |
| Выбрали **Ollama** и нажали **Сохранить** | фоновый `pull` + загрузка модели в память |
| Выбрали **rule_based** / **OpenAI** и сохранили | `keep_alive: 0`, модель выгружается из RAM |

Контейнер Ollama входит в `docker-compose.yml` и стартует и в dev, и в prod. **Модель в RAM** — только пока в веб-настройках выбран provider **Ollama**.

Слева в UI: **«Модель в RAM»** / **«Загрузка…»** — статус обновляется каждые 5 с.

<p align="center">
  <img src="docs/content/settings.svg" alt="Настройки поставщика AI, base URL и состояния модели" width="82%">
</p>

| Режим | Как включить | Что даёт |
| ----- | ------------ | -------- |
| **rule_based** | радиокнопка в Settings | Анализ по правилам, Ollama выгружена |
| **Ollama** | радиокнопка в Settings | LLM-анализ; модель `llama3.2:1b` в RAM пока выбран Ollama |
| **OpenAI** | радиокнопка + API-ключ + base URL | OpenAI-совместимый API (OpenAI, Azure, прокси), Ollama выгружена |

При ошибке Ollama и `AI_FALLBACK_TO_RULE_BASED=true` анализ откатывается на `rule_based`.

---

## AI и диалог

<table>
  <tr>
    <th>Часть системы</th>
    <th>Как работает</th>
    <th>Ollama / OpenAI</th>
  </tr>
  <tr>
    <td><strong>ИИ-чат</strong></td>
    <td>При <code>ollama</code> / <code>openai</code> — свободный диалог (<code>llm_dialogue.py</code>). При <code>rule_based</code> — сценарий</td>
    <td>Чат через выбранный LLM-провайдер в Settings</td>
  </tr>
  <tr>
    <td><strong>Оформление</strong></td>
    <td>После сценария или когда LLM собрал чеклист — автоматически <code>pending_confirm</code> и модалка подтверждения (<code>intake.pipeline</code>)</td>
    <td>Тот же провайдер анализа, что выбран в Settings</td>
  </tr>
  <tr>
    <td><strong>Анализ обращения</strong> (тип, summary, details)</td>
    <td><code>intake.pipeline</code> → <code>analysis/*</code></td>
    <td>Опционально через Settings</td>
  </tr>
  <tr>
    <td><strong>rule_based</strong></td>
    <td>Ключевые слова, regex, RU/EN summary по <code>locale</code></td>
    <td>—</td>
  </tr>
  <tr>
    <td><strong>ollama / openai</strong></td>
    <td>HTTP <code>/v1/chat/completions</code>, JSON-ответ (<code>analysis/llm.py</code>)</td>
    <td>Отдельный сервис Ollama в Compose или OpenAI API</td>
  </tr>
</table>

При провайдере <strong>rule_based</strong> (по умолчанию): ИИ-чат работает <strong>полностью локально</strong> — сценарий по шагам, анализ по правилам, без Ollama и без OpenAI. При <strong>ollama</strong> или <strong>openai</strong>: тот же чеклист полей, но диалог ведёт LLM с уточняющими вопросами.

<table>
  <tr>
    <td width="50%"><strong>Пошаговая ручная форма</strong></td>
    <td width="50%"><strong>ИИ-чат с автоматическим предпросмотром</strong></td>
  </tr>
  <tr>
    <td><img src="docs/content/main-form.svg" alt="Основная форма приёма обращения" width="100%"></td>
    <td><img src="docs/content/new-request-ai-chat.svg" alt="ИИ-чат для сбора обращения" width="100%"></td>
  </tr>
</table>

---

## Возможности

| Область | Что делает |
| ------- | ---------- |
| Текстовая форма | Секционная форма, preview, создание заявки, вложения, locale RU/EN |
| ИИ-чат | FSM или LLM-диалог, диктовка (Web Speech API), вложения в turns, confirm → заявка |
| Заявки | Список с автообновлением, деталь, статусы `open` / `completed`, удаление завершённых |
| Settings | Provider (`rule_based` / `ollama` / `openai`), test-ai, ключ и base URL OpenAI |
| Анализ | `request_type`, `summary`, `details`, `needs_human` — единый JSON |
| Локализация | Интерфейс RU / EN |

<table>
  <tr>
    <td width="50%"><strong>Список заявок</strong></td>
    <td width="50%"><strong>Карточка заявки</strong></td>
  </tr>
  <tr>
    <td><img src="docs/content/requests.svg" alt="Экран списка заявок" width="100%"></td>
    <td><img src="docs/content/request-detail.svg" alt="Экран детальной карточки заявки" width="100%"></td>
  </tr>
</table>

---

## Стек

<table>
  <tr>
    <td><strong>Backend</strong></td>
    <td>FastAPI, SQLAlchemy 2 sync, psycopg, Alembic, Pydantic, httpx</td>
  </tr>
  <tr>
    <td><strong>Frontend</strong></td>
    <td>Vue 3.5, TypeScript, Vite 6, Tailwind CSS 4</td>
  </tr>
  <tr>
    <td><strong>Инфраструктура</strong></td>
    <td>Docker Compose, nginx, PostgreSQL 16, Ollama (в базовом стеке)</td>
  </tr>
  <tr>
    <td><strong>Качество</strong></td>
    <td>uv, ruff, mypy, pytest, pre-commit, mise</td>
  </tr>
</table>

---

## Архитектура

Модульный монолит: **text_channel** и **ai_chat** → **intake.pipeline** → **analysis** → PostgreSQL.

```text
Browser → nginx → FastAPI
                    ├── text_channel ──┐
                    ├── ai_chat ───────┼──► intake.pipeline → analysis
                    └── settings ──────┘         │
                                                 ▼
                                            PostgreSQL
                    analysis ──HTTP──► Ollama / OpenAI (optional)
```

Подробнее: [docs/DEVELOPERS.md](docs/DEVELOPERS.md) — модули, потоки данных, **цветные Mermaid-диаграммы**, Docker, Ollama.

---

## API

REST под `/api/v1/`. Через nginx: `http://localhost/api/v1/…`.

| Метод | Путь | Назначение |
| ----- | ---- | ---------- |
| `GET` | `/health` | liveness |
| `GET` | `/ready` | readiness (PostgreSQL) |
| `POST` | `/intake/text/preview` | превью без сохранения (multipart) |
| `POST` | `/intake/text` | создать обращение (multipart) |
| `GET` | `/requests` | список заявок |
| `GET` | `/requests/{id}` | деталь |
| `PATCH` | `/requests/{id}` | статус |
| `DELETE` | `/requests/{id}` | удаление завершённой заявки (`completed`) |
| `POST` | `/ai-chat/sessions` | новый чат (`locale`, header `X-Client-Key`) |
| `GET` | `/ai-chat/sessions` | список чатов (`client_key` query) |
| `GET` | `/ai-chat/sessions/{id}` | деталь сессии |
| `POST` | `/ai-chat/sessions/{id}/reply` | ответ (multipart) |
| `POST` | `/ai-chat/sessions/{id}/dismiss-preview` | вернуться из preview |
| `POST` | `/ai-chat/sessions/{id}/confirm` | подтверждение → заявка |
| `DELETE` | `/ai-chat/sessions/{id}` | удаление (header `X-Client-Key`) |
| `GET` | `/attachments/{id}` | скачать вложение заявки |
| `GET` | `/chat-attachments/{id}` | скачать вложение из чата |
| `GET` | `/settings` | настройки AI |
| `PATCH` | `/settings` | смена provider |
| `POST` | `/settings/test-ai` | пробный анализ |

### Примеры curl

```bash
# Health
curl -s http://localhost/api/v1/health | jq
curl -s http://localhost/api/v1/ready | jq

# Text preview
curl -s -X POST http://localhost/api/v1/intake/text/preview \
  -F customer_name=Ivan \
  -F contact=+38269123456 \
  -F issue_description="Duplicate charge on invoice." \
  -F locale=en | jq

# AI chat (краткий сценарий)
SESSION=$(curl -s -X POST 'http://localhost/api/v1/ai-chat/sessions?locale=en' | jq -r .session_id)
curl -s -X POST "http://localhost/api/v1/ai-chat/sessions/${SESSION}/reply" -F message=Anna | jq
curl -s -X POST "http://localhost/api/v1/ai-chat/sessions/${SESSION}/reply" -F message='+38269123456' | jq
curl -s -X POST "http://localhost/api/v1/ai-chat/sessions/${SESSION}/reply" \
  -F message='Device not working' | jq
curl -s -X POST "http://localhost/api/v1/ai-chat/sessions/${SESSION}/reply" -F message='tomorrow morning' | jq
curl -s -X POST "http://localhost/api/v1/ai-chat/sessions/${SESSION}/confirm" | jq

# Settings
curl -s http://localhost/api/v1/settings | jq
```

---

## Переменные окружения

Шаблон — [`.env.example`](.env.example). При первом `mise run dev` или `mise run up` создаётся `.env` из него. На продакшене отредактируйте скопированный `.env` (см. комментарии в шаблоне).

| Переменная | Зачем |
| ---------- | ----- |
| `DATABASE_URL` | PostgreSQL для backend |
| `HTTP_PORT` | внешний порт nginx (по умолчанию `80`) |
| `AI_PROVIDER` | значение по умолчанию до смены в UI |
| `AI_FALLBACK_TO_RULE_BASED` | откат на rule_based при сбое LLM |
| `OLLAMA_BASE_URL` | URL Ollama в сети Compose (`http://ollama:11434`) |
| `OLLAMA_MODEL` | имя модели (`llama3.2:1b`) |
| `OPENAI_API_KEY` | ключ OpenAI (опционально) |
| `OPENAI_BASE_URL` | базовый URL OpenAI-совместимого API (`https://api.openai.com`) |
| `OPENAI_MODEL` | модель OpenAI |
| `DOCS_ENABLED` | Swagger `/docs` (`false` в prod) |
| `LOG_LEVEL` | уровень логов |
| `CORS_ORIGINS` | разрешённые origin через запятую |

Загрузки файлов: `backend/data/uploads`.

---

## Качество кода

```bash
mise run lint     # ruff, mypy, pre-commit, vue-tsc
mise run test     # pytest + vitest + npm run build
```

CI: [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — параллельно `pre-commit`, backend (mypy + pytest с PostgreSQL), frontend (typecheck + vitest + build), `docker compose build`.

---

## Тесты

```bash
cd backend && uv run pytest -q    # 120 passed (13 integration skipped без Docker/DB)
cd frontend && npm run test       # 37 passed (vitest, классы эквивалентности)
cd frontend && npm run build
```

---

## Документация

| Файл | Содержание |
| ---- | ---------- |
| [CHANGELOG.md](CHANGELOG.md) | история версий |
| [docs/DEVELOPERS.md](docs/DEVELOPERS.md) | архитектура, модули, потоки, Mermaid-диаграммы |
| [LICENSE](LICENSE) | MIT |

---

## License

MIT — см. [LICENSE](LICENSE).
