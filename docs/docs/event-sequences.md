# Event Sequences

The Mermaid sequence diagram combines implemented Level 1 behavior with clearly separated planned Level 2 and Level 3 scenarios.

## Level 1 implemented flows

- New event and duplicate delivery.
- Sale processing and ledger effect.
- Return/void with an existing sale, including row locking and validation.
- Return/void arriving before its sale, parking, then resolution when the sale is ingested.
- Whole-batch transaction commit.

## Level 2 planned flows

- Late event after 02:00 close and creation of a linked adjustment in the next open business day.
- Offline gift-card redemption checked against an allocated lease / offline limit.

## Level 3 planned flows

- Loyalty earn/burn operations reconciled using a selected convergence strategy.
- Periodic snapshots to accelerate replay.

See `diagrams/event-sequences.mmd`. The Level 2 and Level 3 interactions are target design placeholders, not implemented API behavior.
