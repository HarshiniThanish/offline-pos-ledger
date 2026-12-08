# System Architecture — Levels 1, 2 and 3

## Architecture intent

The target system supports POS terminals that may lose connectivity and later upload queued events to a central ledger. Two FastAPI replicas share one PostgreSQL database. The database, not process memory, is the durable source of truth.

## Level 1 — implemented

- POS batch ingestion through FastAPI.
- Pydantic validation, including timezone-aware event timestamps.
- Idempotency through a unique `events.event_id` and PostgreSQL conflict handling.
- Transactional batch processing and commit.
- Event processing for sales, returns and voids.
- Missing return/void references are parked and reconsidered when the referenced sale arrives.
- Sale-row locking and cumulative-return validation.
- Unique ledger effect per event and unique applied-void-per-sale partial index.
- Daily totals updated with PostgreSQL UPSERT.
- Rebuild harness replays events and verifies the daily-total hash.

## Level 2 — planned

- Store-local business-day closing at 02:00.
- Events received after close but belonging to a closed business day create linked adjustment entries in the next open day.
- Offline gift-card authorization with a defined lease / per-card offline limit and explicit overspend bound.
- Online gift-card redemption remains exact against the central balance.

## Level 3 — planned

- Convergent loyalty earn/burn operations across disconnected stores.
- An explicit negative-balance policy.
- Snapshot-assisted rebuild for very large event histories.

## Deployment and consistency

The current Compose configuration runs PostgreSQL 17 with a persistent named volume and maps host port 5433 to container port 5432. The two API replicas are separate processes connecting to the same database. No load balancer is defined in the supplied Compose file; tests address replicas directly.

See `diagrams/system-architecture.mmd`.
