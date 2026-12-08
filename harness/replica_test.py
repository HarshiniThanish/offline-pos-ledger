
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
from sqlalchemy import select

from app.databases.connection import SessionLocal
from app.models import Event, LedgerEntry

URLS = [
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8001"
]

event_id = f"replica-test-{uuid4()}"

event = {
    "event_id": event_id,
    "store_id": "STORE-001",
    "terminal_id": "REPLICA-TEST",
    "event_type": "sale",
    "occurred_at": "2026-12-08T15:00:00+05:30",
    "amount_minor": 777,
    "payload": {}
}


def send_request(index):
    url = URLS[index % 2]

    with httpx.Client(timeout=30) as client:
        return client.post(
            f"{url}/api/v1/events/batch",
            json={"events": [event]}
        )


def main():
    print("Sending 20 concurrent requests across two replicas...")

    with ThreadPoolExecutor(max_workers=20) as executor:
        responses = list(executor.map(send_request, range(20)))

    assert all(r.status_code == 200 for r in responses), [
        (r.status_code, r.text)
        for r in responses if r.status_code != 200
    ]

    results = [r.json() for r in responses]

    inserted = sum(r["inserted"] for r in results)
    duplicates = sum(r["duplicates"] for r in results)

    print("Inserted:", inserted)
    print("Duplicates:", duplicates)

    assert inserted == 1
    assert duplicates == 19

    with SessionLocal() as db:
        stored_event = db.scalar(
            select(Event).where(Event.event_id == event_id)
        )

        ledger_entries = db.scalars(
            select(LedgerEntry).where(
                LedgerEntry.event_id == event_id
            )
        ).all()

        assert stored_event is not None
        assert stored_event.processing_status == "applied"
        assert len(ledger_entries) == 1
        assert ledger_entries[0].amount_minor == 777

    print("\nTWO-REPLICA TEST PASSED")


if __name__ == "__main__":
    main()
