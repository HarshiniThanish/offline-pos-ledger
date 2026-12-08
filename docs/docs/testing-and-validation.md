# Testing and Validation Evidence

The following results were reported from the project's test runs. They describe the tested implementation and harness scope; they are not a claim that 2,400 independent physical terminals were deployed.

| Validation | Reported result |
|---|---|
| Full pytest suite | 12 passed, 1 Starlette/httpx deprecation warning |
| Two-replica duplicate-delivery test | 20 concurrent requests; 1 inserted, 19 duplicates |
| Load harness | 100,000 deliveries; 88,000 unique; 12,000 duplicates; shuffled order |
| Multi-store / outage harness | 300 stores, 2,400 terminal identities, 20 simulated outages, 24,000 queued events |
| Query + ingestion test | 500 successful queries; 50.39 completed queries/sec; 18.50 ms average; 32 ms P95; 250 queries per replica |
| Atomic batch visibility | 1,000-event batch; observed totals were baseline or final total, no partial total observed |
| Read-model rebuild | Before/after SHA-256 identical |
| Final database audit | 205,119 events; 205,119 applied; 205,119 ledger entries; 0 parked; 0 pending references; 303 ledger groups and 303 daily-total groups; 0 mismatches |
| Restart persistence | Event count, ledger count, daily-total row count and sum unchanged after API replica restart |

## Interpretation and limits

- The outage harness simulates disconnected terminal queues and subsequent uploads; it is not 2,400 independent terminal processes.
- Atomic visibility polling observed no intermediate total. The stronger guarantee comes from the API's single database transaction for each batch.
- Gift-card, loyalty, 02:00 close, late adjustment and snapshot behavior remain Level 2 / Level 3 work.
- A Starlette/httpx deprecation warning was observed; it did not fail the test suite.
