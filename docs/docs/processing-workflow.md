# Processing Workflow

The workflow begins when a terminal creates an event. If connectivity is unavailable, the terminal queues it and uploads it after reconnection. The current repository tests queued/offline behavior through harness simulation; the supplied application code does not show a deployed terminal-side queue component.

For Level 1, the API validates the batch, inserts events idempotently, processes sale/return/void events, parks unresolved references, updates ledger entries and daily totals, and commits the batch. Duplicate event IDs do not create another ledger effect.

Level 2 adds business-day close and late adjustments plus bounded offline gift-card authorization. Level 3 adds convergent loyalty operations, a negative-balance policy and snapshots.

See `diagrams/processing-workflow.mmd`.
