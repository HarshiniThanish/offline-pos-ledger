# Offline-first POS Ledger

An event-driven, offline-first point-of-sale ledger built with **FastAPI, SQLAlchemy and PostgreSQL 17**. The system is being developed against a three-level assessment scope. This repository documentation distinguishes implemented Level 1 behavior from planned Level 2 and Level 3 capabilities.

## Current implementation status

- **Level 1 — implemented and tested:** idempotent batch ingestion, two API replicas sharing PostgreSQL, event and ledger persistence, orphan return/void parking and resolution, financial constraints, per-store daily totals, atomic batch commit, and deterministic daily-total rebuild.
- **Level 2 — planned:** 02:00 business-day close, late-event adjustment entries, and bounded offline gift-card redemption using a lease/limit design.
- **Level 3 — planned:** convergent loyalty balances, explicit negative-balance policy, and snapshots for faster large-scale rebuilds.

## Technology

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL 17
- Docker Compose
- Pytest and custom harness scripts

## Run locally

1. Create and activate a Python virtual environment.
2. Install the project's dependencies.
3. Configure `DATABASE_URL` in `.env`.
4. Start PostgreSQL with `docker compose up -d`.
5. Apply migrations with `alembic upgrade head`.
6. Start each API replica on its configured port, for example ports 8000 and 8001:
   `uvicorn app.main:app --host 127.0.0.1 --port 8000`
7. Open `/docs` for the FastAPI interface.

Do not commit `.env` or real credentials.

## API

- `POST /api/v1/events/batch` — accepts 1–1000 events per request.
- `GET /api/v1/events/daily-totals?store_id=...&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` — returns daily totals.
- `GET /health` — health endpoint.

## Documentation

- `DESIGN.md` — concise two-page technical design.
- `docs/architecture.md` — complete three-level architecture.
- `docs/database-design.md` — implemented schema and ER diagram.
- `docs/event-sequences.md` — Level 1 flows and planned Level 2/3 flows.
- `docs/processing-workflow.md` — end-to-end event lifecycle.
- `docs/testing-and-validation.md` — test evidence and scope notes.
- `docs/diagrams/` — editable Mermaid source diagrams.

**Status convention:** green = implemented Level 1; amber = planned Level 2; purple = planned Level 3. Planned elements are not represented as completed features.
