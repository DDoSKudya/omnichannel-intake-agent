# Changelog

## 1.0.0 — 2026-07-10

First production-ready release.

### Features

- Unified intake pipeline for two channels: structured text form and guided AI chat
- Text intake: multipart form, preview → confirm → create, file attachments, RU/EN summary via `rule_based`
- AI chat: rule-based or LLM dialogue (`ollama` / `openai`) with shared intake checklist (`llm_dialogue.py`, `intake_flow.py`, `intake_checklist.py`)
- AI chat: checklist phases — required fields → optional offer → optional fields → preview
- AI chat: automatic preview modal when checklist is complete (no manual «Prepare» in UI)
- AI chat: per-session UI state — switch chats while another session waits for model reply
- AI chat: local transcript slot sync as fallback; image attachments encoded for vision-capable models
- AI chat: `dismiss-preview` returns session to `active` for further dialogue
- AI chat: browser speech input, turn attachments
- Request list and detail with status (`open` / `completed`), PATCH and DELETE
- Request list/detail: locale-aware summary on frontend (`formatRequestSummary`)
- Settings UI and API: switch AI provider (`rule_based`, `ollama`, `openai`), test-ai endpoint
- Settings: configurable OpenAI-compatible base URL (`openai_base_url`) and free-text model name
- Settings: live provider status with error details; spinner on save; Ollama model load/unload on provider change
- LLM analysis: tolerant JSON parsing (`null` details, missing `needs_human`)
- Vue SPA: Requests, Intake (form + chat split), Detail, Settings; interface RU / EN
- Attachment preview modal, horizontal scroll for file chips, image preview in chat

### Infrastructure

- Modular monolith: FastAPI, SQLAlchemy sync, PostgreSQL 16, nginx, Docker Compose
- Ollama container in base `docker-compose.yml`; `infra/ollama/entrypoint.sh`; OpenAI via API key
- Alembic migrations, disk upload storage, health/ready endpoints
- `scripts/setup_env.py` — create `.env` from `.env.example` when missing (`mise run dev|up|lint|test`)
- Mise tasks: `up`, `down`, `dev`, `lint`, `test`
- Single `.env.example` template (removed `.env.production.example`)

### Tests

- Frontend: vitest unit tests for pure utils (`requestSummary`, `fileExtension`, `typingDelay`, `spokenPhone`, `intakeFields`) — 37 tests, equivalence classes P0/P1
- Backend: parametrized tests for `sanitize_intake_details`, `parse_locale`, HTTP probe statuses, optional-offer replies, intake flow, LLM dialogue, Ollama runtime
- Totals: **120 passed** backend (13 integration with PostgreSQL), **37 passed** frontend

### Documentation

- Add `docs/DEVELOPERS.md` — full developer guide in Russian with Mermaid diagrams and call-chain catalog
- Remove `docs/architecture-diagram.md` (content merged into DEVELOPERS.md)
- README: actual API routes, modes, test counts, CI layout

### CI / quality

- Pre-commit: merge conflicts, YAML/JSON/TOML, EOF/whitespace, large files (512 KB), private-key detection, ruff
- Pre-commit: block accidental commit of `.env`, local `.env.*` overrides, and `data/uploads/*`
- CI (`.github/workflows/ci.yml`): parallel jobs — `pre-commit`, backend (`mypy`, Alembic migrate, `pytest` with PostgreSQL 16), frontend (`typecheck`, vitest, build), `docker compose build`
- GitHub Actions cache for `uv` and `npm`

### Improvements

- Renamed `voice_channel` → `ai_chat`; API `/api/v1/ai-chat/sessions`
- AI analysis fallback to `rule_based` when Ollama/OpenAI unavailable
