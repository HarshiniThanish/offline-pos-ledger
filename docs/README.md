# Offline-First POS Ledger

A reliable, event-driven POS ledger designed to handle intermittent connectivity, duplicate transaction delivery, out-of-order events, and concurrent financial operations.

Built with **Python, FastAPI, SQLAlchemy and PostgreSQL 17**, the system uses a shared transactional database to maintain consistent financial records across multiple API replicas.

The project follows a three-level implementation scope, progressively extending the core ledger with business-day handling, gift-card protection and convergent loyalty accounting.

## 1. Project Overview

Retail POS terminals cannot always maintain a connection to a central server. During connectivity outages, terminals must continue recording transactions and synchronize them when the connection is restored.

This introduces several challenges:

- The same transaction may be uploaded multiple times.
- Events may arrive in a different order from when they occurred.
- Returns and voids may arrive before their original sales.
- Multiple terminals may attempt financial operations concurrently.
- Financial totals must remain consistent across stores and business dates.

This project addresses these challenges through idempotent event ingestion, transactional ledger processing, database-level constraints and rebuildable read models.

## 2. Implementation Status

| Level | Scope | Status |
|---|---|---|
| Level 1 | Event ingestion, financial ledger, duplicate handling, out-of-order references and daily totals | Implemented and tested |
| Level 2 | Business-day closure, late-event adjustments and offline gift-card protection | Planned |
| Level 3 | Convergent loyalty balances, negative-balance policy and snapshots | Planned |

**Current scope:** Level 1 is implemented. Level 2 and Level 3 are documented as future extensions and are not represented as completed functionality.

## 3. Architecture

The application follows a modular monolith architecture.

- POS terminals maintain local event queues during connectivity outages.
- Two stateless FastAPI replicas accept and process incoming batches.
- PostgreSQL acts as the authoritative data store shared by both replicas.
- Database constraints and transactions protect financial consistency.
- Daily totals are maintained as derived read models and can be reconstructed from ledger entries.

The architecture is designed to keep financial state independent of individual API instances.

**Technology stack**

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| API framework | FastAPI |
| Request validation | Pydantic |
| ORM | SQLAlchemy |
| Database | PostgreSQL 17 |
| Database migrations | Alembic |
| Containerization | Docker Compose |
| Testing | Pytest and custom Python harnesses |

See [`docs/architecture.md`](docs/architecture.md) for the complete three-level architecture.

## 4. Level 1 Features

### Event ingestion and idempotency
- Batch ingestion supporting 1–1000 events per request.
- Unique event IDs prevent duplicate financial effects.
- Two API replicas share the same PostgreSQL database.
- Batch processing uses a single database transaction.

### Financial transaction processing
- Sale, return and void event processing.
- Returns and voids referencing unavailable sales are parked.
- Pending references are resolved when the original sale arrives.
- Cumulative returns cannot exceed the original sale amount.
- Multiple applied voids against the same sale are prevented.
- Cross-store transaction references are rejected.
- Concurrent financial operations are protected using database locking and constraints.

### Read models and recovery
- Store-wise daily financial totals.
- Transactional updates to ledger entries and daily totals.
- Daily totals can be rebuilt from ledger entries.
- SHA-256 comparison verifies deterministic reconstruction.

## 5. Getting Started

### Prerequisites

- Python 3.12
- Docker Desktop with the Linux container engine enabled
- Docker Compose
- Git

### Run using Docker Compose

Clone the repository:

```bash
git clone <https://github.com/HarshiniThanish/offline-pos-ledger>
cd offline-pos-ledger
```

Create a `.env` file if required by your local development configuration. Do not commit credentials.

Build and start the application:

```bash
docker compose up --build -d
```

Check the running containers:

```bash
docker compose ps
```

Check application and migration logs:

```bash
docker compose logs migrate
docker compose logs api1
docker compose logs api2
```

The API replicas should be available at:

| Service | Address |
|---|---|
| API Replica 1 | http://localhost:8000 |
| API Replica 2 | http://localhost:8001 |
| API documentation | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

Both replicas use the PostgreSQL service configured in Docker Compose.

### Stop the application

```bash
docker compose down
```

The named PostgreSQL volume preserves database data when containers are stopped or recreated. Avoid `docker compose down -v` unless you intentionally want to delete that data.

## 6. API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/events/batch` | Submit a batch of events |
| GET | `/api/v1/events/daily-totals` | Retrieve store-wise daily totals |
| GET | `/health` | Check API health |

Example daily-total query:

```http
GET /api/v1/events/daily-totals?store_id=STORE001&start_date=2026-12-01&end_date=2026-12-09
```

Interactive API documentation is available through FastAPI Swagger UI at `/docs`.

## 7. Testing and Validation

The project includes automated tests and independent harness scripts focused on financial correctness, concurrency and failure scenarios.

Run the automated test suite:

```bash
python -m pytest -v
```

Available validation scripts include:

| Script | Purpose |
|---|---|
| `harness/load_test.py` | Duplicate-heavy event ingestion |
| `harness/replica_test.py` | Concurrent ingestion across two API replicas |
| `harness/query_load_test.py` | Query throughput during ingestion |
| `harness/atomic_batch_test.py` | Atomic batch visibility |
| `harness/multi_store_outage_test.py` | Multi-store offline synchronization simulation |
| `harness/audit.py` | Ledger and daily-total consistency audit |
| `harness/rebuild_read_model.py` | Daily-total reconstruction and hash comparison |

### Latest Level 1 verification

- 13 automated tests passed.
- 100,000 event deliveries tested, including 12% duplicates.
- Two-replica test accepted one copy of a concurrently submitted duplicate event.
- Query throughput measured at 50.39 completed queries per second in the local test environment.
- Simulated 300 stores, 2,400 terminals and 20 connectivity outages.
- Database audit verified 205,138 events and ledger entries across 303 store-day groups, with zero mismatches.

These results are from the recorded local test runs, not production capacity measurements. The outage test simulates event accumulation and synchronization rather than operating physical POS terminals.

## 8. Project Structure

```text
offline-pos-ledger/
│
├── app/
│   ├── api/
│   │   └── routes/
│   ├── databases/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── main.py
│
├── migrations/
│   └── versions/
│
├── tests/
│   ├── test_events.py
│   └── test_financial_constraints.py
│
├── harness/
│   ├── load_test.py
│   ├── replica_test.py
│   ├── query_load_test.py
│   ├── atomic_batch_test.py
│   ├── multi_store_outage_test.py
│   ├── audit.py
│   └── rebuild_read_model.py
│
├── docs/
│   ├── architecture.md
│   ├── database-design.md
│   ├── event-sequences.md
│   ├── processing-workflow.md
│   ├── testing-and-validation.md
│   └── diagrams/
│
├── tests/
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
└── README.md
```

## 9. Known Limitations and Future Work

The current implementation establishes the Level 1 financial ledger. The following capabilities remain outside its completed scope:

**Level 2**
- Store-local business-day closure at 02:00.
- Adjustment entries for events received after business-day closure.
- Offline gift-card spending leases and configurable overspend limits.
- Exact centralized validation for online gift-card redemptions.

**Level 3**
- Convergent loyalty balances across stores.
- Explicit handling of negative loyalty balances.
- Snapshot-assisted reconstruction for large event histories.

The current outage and load tests are simulations. Production deployment would require further capacity testing, monitoring, security hardening and operational validation.

## 10. Design Documentation

Additional technical documentation is available in [`docs/`](docs/):

- [Engineering Design](DESIGN.md)
- [System Architecture](docs/architecture.md)
- [Database Design](docs/database-design.md)
- [Event Sequences](docs/event-sequences.md)
- [Processing Workflow](docs/processing-workflow.md)
- [Testing and Validation](docs/testing-and-validation.md)

---

**Project focus:** Financial correctness under duplicate delivery, out-of-order events, concurrent processing and intermittent connectivity.