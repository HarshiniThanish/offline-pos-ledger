
import random
from collections import defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.databases.connection import SessionLocal
from app.models import DailyTotal, Store


random.seed(42)

BASE_URL = "http://127.0.0.1:8000"

STORE_COUNT = 300
TERMINALS_PER_STORE = 8
TOTAL_TERMINALS = STORE_COUNT * TERMINALS_PER_STORE

OUTAGE_COUNT = 20
EVENTS_PER_TERMINAL = 10
BATCH_SIZE = 1000

TIMEZONE = ZoneInfo("Asia/Kolkata")
START = datetime(2026, 12, 9, 0, 0, tzinfo=TIMEZONE)


def create_stores():
    print("Creating 300 stores...")

    stores = [
        {
            "id": f"MULTI-STORE-{i:03d}",
            "name": f"Test Store {i:03d}",
            "timezone": "Asia/Kolkata"
        }
        for i in range(1, STORE_COUNT + 1)
    ]

    with SessionLocal() as db:
        statement = insert(Store).values(stores)
        statement = statement.on_conflict_do_nothing(
            index_elements=["id"]
        )
        db.execute(statement)
        db.commit()

    print("300 stores ready.")


def get_totals():
    with SessionLocal() as db:
        rows = db.execute(
            select(
                DailyTotal.store_id,
                DailyTotal.business_date,
                DailyTotal.net_total_minor
            ).where(
                DailyTotal.store_id.like("MULTI-STORE-%")
            )
        ).all()

        return {
            (store_id, day): total
            for store_id, day, total in rows
        }


def upload_batch(client, batch):
    response = client.post(
        "/api/v1/events/batch",
        json={"events": batch}
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Upload failed: {response.status_code} "
            f"{response.text}"
        )


def main():
    create_stores()

    baseline = get_totals()

    # Each outage has its own offline event queue.
    outage_queues = defaultdict(list)

    expected = defaultdict(int)

    print("\nGenerating 2,400 POS terminals...")

    terminal_count = 0

    for store_number in range(1, STORE_COUNT + 1):

        store_id = f"MULTI-STORE-{store_number:03d}"

        for terminal_number in range(1, TERMINALS_PER_STORE + 1):

            terminal_count += 1

            terminal_id = (
                f"{store_id}-POS-{terminal_number:02d}"
            )

            # Distribute terminals across 20 outage scenarios.
            outage_id = (terminal_count - 1) % OUTAGE_COUNT

            # Each outage lasts between 1 and 6 hours.
            outage_duration = random.randint(1, 6) * 3600

            outage_start = START + timedelta(
                minutes=outage_id * 30
            )

            for event_number in range(EVENTS_PER_TERMINAL):

                event_id = (
                    f"multi-{store_number}-"
                    f"{terminal_number}-{event_number}"
                )

                seconds = random.randint(
                    0,
                    outage_duration
                )

                occurred_at = (
                    outage_start + timedelta(seconds=seconds)
                )

                amount = random.randint(100, 10000)

                event = {
                    "event_id": event_id,
                    "store_id": store_id,
                    "terminal_id": terminal_id,
                    "event_type": "sale",
                    "occurred_at": occurred_at.isoformat(),
                    "amount_minor": amount,
                    "payload": {
                        "outage_id": outage_id
                    }
                }

                outage_queues[outage_id].append(event)

                business_date = occurred_at.date()

                expected[(store_id, business_date)] += amount

    total_events = sum(
        len(queue)
        for queue in outage_queues.values()
    )

    print("\n===== SIMULATION SUMMARY =====")
    print(f"Stores: {STORE_COUNT}")
    print(f"POS terminals: {TOTAL_TERMINALS}")
    print(f"Outage scenarios: {OUTAGE_COUNT}")
    print(f"Events per terminal: {EVENTS_PER_TERMINAL}")
    print(f"Total queued events: {total_events}")

    assert terminal_count == TOTAL_TERMINALS
    assert total_events == (
        TOTAL_TERMINALS * EVENTS_PER_TERMINAL
    )

    print("\nAll terminals are offline during their assigned outage.")
    print("Uploading queued events after simulated reconnection...\n")

    with httpx.Client(
        base_url=BASE_URL,
        timeout=120
    ) as client:

        for outage_id in range(OUTAGE_COUNT):

            queue = outage_queues[outage_id]

            print(
                f"Outage {outage_id + 1}/{OUTAGE_COUNT}: "
                f"Uploading {len(queue)} queued events"
            )

            for start_index in range(
                0,
                len(queue),
                BATCH_SIZE
            ):
                batch = queue[
                    start_index:start_index + BATCH_SIZE
                ]

                upload_batch(client, batch)

    print("\nChecking store-wise daily totals...")

    actual = get_totals()

    mismatches = []

    for key, expected_total in expected.items():

        actual_delta = (
            actual.get(key, 0) - baseline.get(key, 0)
        )

        if actual_delta != expected_total:
            mismatches.append(
                (key, expected_total, actual_delta)
            )

    if mismatches:
        print("\nFAILED: Store total mismatches found.")

        for mismatch in mismatches[:10]:
            print(mismatch)

        raise AssertionError(
            f"{len(mismatches)} store-day mismatches"
        )

    print("\n===== MULTI-STORE OUTAGE TEST PASSED =====")
    print(f"Stores tested: {STORE_COUNT}")
    print(f"POS terminals tested: {TOTAL_TERMINALS}")
    print(f"Outages simulated: {OUTAGE_COUNT}")
    print(f"Events uploaded: {total_events}")
    print("All store-wise daily totals match.")


if __name__ == "__main__":
    main()
