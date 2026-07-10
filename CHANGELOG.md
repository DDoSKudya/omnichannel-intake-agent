# Changelog

## Unreleased

### Features

- AI chat: automatic confirmation modal when intake checklist is complete (no manual «Prepare» button)
- AI chat: per-session UI state — switch chats while another session waits for LLM reply
- AI chat: full intake checklist in LLM mode (required → optional offer → optional fields)
- Settings: configurable OpenAI-compatible base URL (`openai_base_url`) and free-text model name
- Settings: live provider status with error details; spinner on save
- Request list/detail: locale-aware summary formatting on frontend (`formatRequestSummary`)
- LLM analysis: tolerant JSON parsing (`null` details, missing `needs_human`)

### Tests

- Frontend: vitest unit tests for pure utils (`requestSummary`, `fileExtension`, `typingDelay`, …) — equivalence classes P0/P1
- Backend: parametrized tests for `sanitize_intake_details`, `parse_locale`, HTTP probe statuses, optional-offer replies

### Documentation

- Add `docs/DEVELOPERS.md` — full developer guide in Russian with Mermaid diagrams
- Remove `docs/architecture-diagram.md` (content merged into DEVELOPERS.md)
- Ollama: web settings load/unload model; ollama service in base compose (dev + prod)
- Single `.env.example` template (removed `.env.production.example`)
- Mise: only `up`, `down`, `dev`, `lint`, `test`; `.env` auto-created in those tasks
- Sync README/DEVELOPERS with auto-preview flow, OpenAI base URL, test counts

## 1.0.0 — 2026-07-10

First production-ready release.

### Features

- Unified intake pipeline for two channels: structured text form and guided AI chat
- Text intake: multipart form, preview → confirm → create, file attachments, RU/EN summary via `rule_based`
- AI chat: rule-based dialogue or LLM dialogue (name, contact, issue, callback, optional fields), browser speech input, turn attachments
- Request list and detail with status (`open` / `completed`), PATCH and DELETE
- Settings UI and API: switch AI provider (`rule_based`, `ollama`, `openai`), test-ai endpoint
- Vue SPA: Requests, Intake (form + chat split), Detail, Settings; interface RU / EN
- Attachment preview modal, horizontal scroll for file chips, image preview in chat

### Infrastructure

- Modular monolith: FastAPI, SQLAlchemy sync, PostgreSQL 16, nginx, Docker Compose
- Ollama service in base compose stack; OpenAI via API key
- Alembic migrations, disk upload storage, health/ready endpoints
- `mise` tasks (`dev`, `up`, `down`, `lint`, `test`), pre-commit, CI on `develop`
- Architecture diagram and reviewer README

### Improvements

- Renamed `voice_channel` → `ai_chat`; API `/api/v1/ai-chat/sessions`
- AI analysis fallback to `rule_based` when Ollama/OpenAI unavailable
