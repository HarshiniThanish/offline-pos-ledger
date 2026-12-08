
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.databases.connection import SessionLocal
from app.models import Event, LedgerEntry

client = TestClient(app)


def make_event(event_id, event_type="sale", amount=1000,
               reference_event_id=None):
    return {
        "event_id": event_id,
        "store_id": "STORE-001",
        "terminal_id": "POS-TEST",
        "event_type": event_type,
        "occurred_at": "2026-12-08T10:00:00+05:30",
        "reference_event_id": reference_event_id,
        "amount_minor": amount,
        "payload": {}
    }


def get_event_status(event_id):
    with SessionLocal() as db:
        event = db.scalar(
            select(Event).where(Event.event_id == event_id)
        )
        return event.processing_status if event else None


def get_ledger_amount(event_id):
    with SessionLocal() as db:
        entry = db.scalar(
            select(LedgerEntry).where(
                LedgerEntry.event_id == event_id
            )
        )
        return entry.amount_minor if entry else None


def test_duplicate_event_is_processed_once():
    event_id = f"duplicate-{uuid4()}"

    event = make_event(event_id)

    first = client.post(
        "/api/v1/events/batch",
        json={"events": [event]}
    )
    second = client.post(
        "/api/v1/events/batch",
        json={"events": [event]}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["inserted"] == 1
    assert second.json()["duplicates"] == 1

    assert get_event_status(event_id) == "applied"
    assert get_ledger_amount(event_id) == 1000


def test_return_before_sale_is_resolved():
    return_id = f"return-{uuid4()}"
    sale_id = f"sale-{uuid4()}"

    events = [
        make_event(return_id, "return", 300, sale_id),
        make_event(sale_id, "sale", 1000)
    ]

    response = client.post(
        "/api/v1/events/batch",
        json={"events": events}
    )

    assert response.status_code == 200
    assert get_event_status(return_id) == "applied"
    assert get_event_status(sale_id) == "applied"
    assert get_ledger_amount(return_id) == -300
    assert get_ledger_amount(sale_id) == 1000


def test_void_before_sale_is_resolved():
    void_id = f"void-{uuid4()}"
    sale_id = f"sale-{uuid4()}"

    events = [
        make_event(void_id, "void", None, sale_id),
        make_event(sale_id, "sale", 2000)
    ]

    response = client.post(
        "/api/v1/events/batch",
        json={"events": events}
    )

    assert response.status_code == 200
    assert get_event_status(void_id) == "applied"
    assert get_event_status(sale_id) == "applied"
    assert get_ledger_amount(void_id) == -2000
    assert get_ledger_amount(sale_id) == 2000


def test_concurrent_duplicate_delivery():
    event_id = f"concurrent-{uuid4()}"
    event = make_event(event_id)

    def send_event():
        return client.post(
            "/api/v1/events/batch",
            json={"events": [event]}
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(executor.map(
            lambda _: send_event(), range(5)
        ))

    assert all(response.status_code == 200 for response in responses)

    inserted_count = sum(
        response.json()["inserted"] for response in responses
    )

    assert inserted_count == 1
    assert get_event_status(event_id) == "applied"
    assert get_ledger_amount(event_id) == 1000



def test_batch_rolls_back_when_one_event_fails():
    valid_id = f"atomic-valid-{uuid4()}"
    invalid_id = f"atomic-invalid-{uuid4()}"

    valid_event = make_event(valid_id, "sale", 1500)

    invalid_event = make_event(invalid_id, "sale", 2000)
    invalid_event["store_id"] = "NONEXISTENT-STORE"

    response = client.post(
        "/api/v1/events/batch",
        json={"events": [valid_event, invalid_event]}
    )

    assert response.status_code != 200

    # Neither event should have been committed.
    assert get_event_status(valid_id) is None
    assert get_event_status(invalid_id) is None

    # The valid event must not have created a ledger entry.
    assert get_ledger_amount(valid_id) is None

