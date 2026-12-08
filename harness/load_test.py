
import random
from collections import defaultdict
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select

from app.databases.connection import SessionLocal
from app.models import DailyTotal


random.seed(42)

BASE_URL = "http://127.0.0.1:8000"
STORE_ID = "STORE-001"
TIMEZONE = ZoneInfo("Asia/Kolkata")

TOTAL_DELIVERIES = 100_000
DUPLICATES = 12_000
UNIQUE_EVENTS = TOTAL_DELIVERIES - DUPLICATES
RETURN_COUNT = int(UNIQUE_EVENTS * 0.03)
SALE_COUNT = UNIQUE_EVENTS - RETURN_COUNT
BATCH_SIZE = 1000


def get_totals():
    with SessionLocal() as db:
        rows = db.execute(
            select(
                DailyTotal.business_date,
                DailyTotal.net_total_minor
            ).where(
                DailyTotal.store_id == STORE_ID
            )
        ).all()

        return {day: total for day, total in rows}


def create_timestamp(start, seconds):
    return (
        start + timedelta(seconds=seconds)
    ).isoformat()


def main():
    print("Capturing baseline totals...", flush=True)
    baseline = get_totals()

    start = datetime(2026, 12, 7, tzinfo=TIMEZONE)

    sales = []
    expected = defaultdict(int)

    # Generate sales
    print("Generating sales...", flush=True)

    for i in range(SALE_COUNT):
        event_id = f"load-sale-{uuid4()}"
        amount = random.randint(100, 10000)
        seconds = random.randint(0, 86400)

        occurred_at = create_timestamp(start, seconds)

        business_date = (
            start + timedelta(seconds=seconds)
        ).date()

        sales.append({
            "event_id": event_id,
            "store_id": STORE_ID,
            "terminal_id": "LOAD-POS",
            "event_type": "sale",
            "occurred_at": occurred_at,
            "amount_minor": amount,
            "payload": {}
        })

        expected[business_date] += amount

        if (i + 1) % 10000 == 0:
            print(f"Generated {i + 1}/{SALE_COUNT} sales")

    # Generate returns
    print("Generating returns...", flush=True)

    selected_sales = random.sample(
        sales,
        RETURN_COUNT
    )

    returns = []

    for sale in selected_sales:
        amount = random.randint(
            1,
            sale["amount_minor"]
        )

        seconds = random.randint(86400, 172799)

        returns.append({
            "event_id": f"load-return-{uuid4()}",
            "store_id": STORE_ID,
            "terminal_id": "LOAD-POS",
            "event_type": "return",
            "occurred_at": create_timestamp(start, seconds),
            "reference_event_id": sale["event_id"],
            "amount_minor": amount,
            "payload": {}
        })

        business_date = (
            start + timedelta(seconds=seconds)
        ).date()

        expected[business_date] -= amount

    # Combine all unique events
    unique_events = sales + returns

    # Generate duplicate deliveries
    duplicates = random.choices(
        unique_events,
        k=DUPLICATES
    )

    # Combine and shuffle every delivery
    deliveries = unique_events + duplicates

    random.shuffle(deliveries)

    # Identify returns delivered before their sales
    sale_positions = {
        event["event_id"]: index
        for index, event in enumerate(deliveries)
        if event["event_type"] == "sale"
    }

    orphan_returns_delivered_first = sum(
        1
        for index, event in enumerate(deliveries)
        if event["event_type"] == "return"
        and sale_positions[event["reference_event_id"]] > index
    )

    assert len(deliveries) == TOTAL_DELIVERIES

    print("\n===== DELIVERY GENERATION SUMMARY =====")
    print(f"Total deliveries: {len(deliveries)}")
    print(f"Unique events: {len(unique_events)}")
    print(f"Sales: {SALE_COUNT}")
    print(f"Returns: {RETURN_COUNT}")
    print(f"Duplicates: {len(duplicates)}")
    print(
        "Returns delivered before referenced sales:",
        orphan_returns_delivered_first
    )

    # Upload batches
    print("\nUploading batches...", flush=True)

    with httpx.Client(
        base_url=BASE_URL,
        timeout=120
    ) as client:

        for start_index in range(
            0,
            len(deliveries),
            BATCH_SIZE
        ):

            batch = deliveries[
                start_index:start_index + BATCH_SIZE
            ]

            response = client.post(
                "/api/v1/events/batch",
                json={"events": batch}
            )

            if response.status_code != 200:
                raise RuntimeError(
                    f"Batch failed at {start_index}: "
                    f"{response.status_code} "
                    f"{response.text}"
                )

            completed = min(
                start_index + BATCH_SIZE,
                TOTAL_DELIVERIES
            )

            print(
                f"Uploaded {completed}/{TOTAL_DELIVERIES}",
                flush=True
            )

    # Validate daily totals
    print("\nChecking daily totals...", flush=True)

    actual = get_totals()

    for day, expected_delta in expected.items():

        actual_delta = (
            actual.get(day, 0) - baseline.get(day, 0)
        )

        if actual_delta != expected_delta:
            raise AssertionError(
                f"Mismatch on {day}: "
                f"expected {expected_delta}, "
                f"got {actual_delta}"
            )

    print("\n===== LOAD TEST PASSED =====")
    print(f"Total deliveries: {TOTAL_DELIVERIES}")
    print(f"Unique events: {UNIQUE_EVENTS}")
    print(f"Sales: {SALE_COUNT}")
    print(f"Returns: {RETURN_COUNT}")
    print(f"Duplicates: {DUPLICATES}")
    print(
        "Returns delivered before referenced sales:",
        orphan_returns_delivered_first
    )
    print("All daily totals match expected values.")


if __name__ == "__main__":
    main()
