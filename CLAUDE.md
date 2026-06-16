# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WhatsApp automation system for barbershops. Sends automatic appointment reminders (24h and 1h before) via the [Evolution API](https://doc.evolution-api.com). Supports two operational modes: **standalone** (SQLite only) and **integrated** (reads clients/appointments from a Supabase-backed panel called "Barbeiro").

## Development Commands

```bash
# Setup
cp .env.example .env
pip install -r requirements.txt

# Run locally (hot reload)
uvicorn app.main:app --reload

# Run with Docker
docker-compose up -d

# Interactive API docs (after starting)
open http://localhost:8000/docs
```

There is no test suite and no linter configured in this project.

## Architecture

### Dual-Mode Operation

The system auto-detects its mode from environment variables:
- **Standalone mode**: `SUPABASE_URL`/`SUPABASE_KEY` are unset → all data lives in local SQLite (`barber.db`), managed via SQLAlchemy models.
- **Supabase-integrated mode**: both are set → clients and appointments are read from Supabase; SQLite is used only for `message_logs` and `reminder_tracking` (to avoid re-sending reminders).

Check `settings.supabase_enabled` (property in `app/config.py`) anywhere mode-branching is needed. The reminder services are entirely separate files: `services/reminder.py` (standalone) vs `services/supabase_reminder.py` (integrated).

### Request Lifecycle

```
HTTP Request
  → app/routers/*.py          # FastAPI route handler, uses Depends(get_db)
  → app/agent/messaging_agent.py  # orchestrates message sends (manual/broadcast/remind)
  → app/services/whatsapp.py  # httpx call to Evolution API
  → app/models/message_log.py # persists result (sent/failed) to SQLite
```

### Scheduler

`app/services/scheduler.py` uses APScheduler to call `_run_reminder_job()` every 5 minutes. This job:
1. Checks `settings.supabase_enabled`
2. Calls the appropriate `process_reminders()` function
3. Sends WhatsApp messages for appointments falling within the 24h→23h or 1h→0h windows
4. Marks `reminder_24h_sent` / `reminder_1h_sent` flags to prevent duplicate sends (standalone) or inserts into `reminder_tracking` (Supabase mode)

The scheduler is started/stopped via FastAPI's `lifespan` context manager in `app/main.py`.

### Key Singletons

| Object | File | How to access |
|--------|------|---------------|
| Settings | `app/config.py` | `get_settings()` (LRU-cached) |
| Supabase client | `app/supabase_client.py` | `get_supabase()` (LRU-cached) |
| WhatsAppService | `app/services/whatsapp.py` | Module-level `whatsapp_service`; routers also instantiate it directly |

### Phone Number Convention

All phone numbers are stored and sent in Brazilian international format without `+`: `5511999999999`. The `CustomerCreate` schema (`app/schemas/customer.py`) normalizes input by stripping non-digits and prepending `55` if missing.

### Database

Tables are created on startup via `create_tables()` in `app/database.py` (calls `Base.metadata.create_all`). There are no Alembic migrations in active use — `alembic` is listed in `requirements.txt` but not configured. Schema changes require manual table recreation or raw SQL (see `supabase/add_message_logs.sql` for a migration example).

SQLAlchemy sessions are injected via `Depends(get_db)` in every router. The `MessagingAgent` receives the session in its constructor and must be instantiated per-request.

## Environment Variables

All settings are in `app/config.py` as a Pydantic `BaseSettings` class. Key variables:

| Variable | Purpose |
|----------|---------|
| `EVOLUTION_API_URL` | Base URL of the Evolution API instance |
| `EVOLUTION_API_KEY` | API key (sent as `apikey` header) |
| `EVOLUTION_INSTANCE` | WhatsApp instance name in Evolution |
| `SUPABASE_URL` / `SUPABASE_KEY` | Enables Supabase-integrated mode when both are set |
| `SUPABASE_BARBER_ID` | Optional UUID to filter appointments by a specific barber |
| `REMINDER_HOURS_BEFORE` | First reminder window (default: 24) |
| `REMINDER_HOURS_BEFORE_2` | Second reminder window, set to 0 to disable (default: 1) |
| `TIMEZONE` | Scheduler timezone (default: `America/Sao_Paulo`) |
