# Database Design

## Implemented entities

| Table | Purpose | Key constraints |
|---|---|---|
| `stores` | Store identity and IANA timezone | `id` primary key |
| `events` | Incoming immutable event record and processing state | UUID primary key; unique `event_id`; store FK; event-type and status checks |
| `ledger_entries` | Applied financial effect | UUID primary key; unique `event_id`; event and store FKs |
| `pending_references` | Unresolved event-to-sale dependency | UUID primary key; unique event FK; reference identifier retained as text |
| `daily_totals` | Rebuildable store/day aggregate | Integer primary key; store FK; unique `(store_id, business_date)` |

`events.reference_event_id` is an application-level reference identifier, not a foreign key. `pending_references.reference_event_id` is also text rather than an FK. The ER diagram therefore does not draw either as a relational FK.

## Important invariants

- A unique event ID prevents duplicate event records.
- A unique ledger event ID permits at most one ledger effect per event.
- The partial unique index `uq_one_applied_void_per_sale` permits at most one applied void per referenced sale.
- A return or void must reference a sale in the same store.
- Cumulative applied returns cannot exceed the original sale amount.
- A sale with a return cannot subsequently be voided; a voided sale cannot subsequently be returned.
- Daily totals are aggregates of ledger entries and can be reconstructed.

## ER diagram

See `diagrams/er-diagram.mmd`. The `daily_totals` relationship to `stores` is shown; its composite unique constraint is `(store_id, business_date)`.
