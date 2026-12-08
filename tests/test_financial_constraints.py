
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

STORE = "STORE-001"
OTHER_STORE = "MULTI-STORE-001"
TERMINAL = "EDGE-TEST-TERMINAL"

def event(
    event_id,
    event_type,
    amount=None,
    reference=None,
    store=STORE,
):
    data = {
        "event_id": f"{event_id}-{uuid4().hex[:8]}",
        "store_id": store,
        "terminal_id": TERMINAL,
        "event_type": event_type,
        "occurred_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "reference_event_id": reference,
        "amount_minor": amount,
        "payload": {},
    }

    return data


def upload(events):
    return client.post(
        "/api/v1/events/batch",
        json={"events": events},
    )


def test_multiple_voids_are_rejected():

    sale = event("sale", "sale", 1000)
    sale_id = sale["event_id"]

    void1 = event(
        "void1",
        "void",
        reference=sale_id,
    )

    void2 = event(
        "void2",
        "void",
        reference=sale_id,
    )

    first = upload([sale, void1])
    assert first.status_code in (200, 201)

    second = upload([void2])

    assert second.status_code >= 400


def test_returns_cannot_exceed_sale_amount():

    sale = event("sale", "sale", 1000)
    sale_id = sale["event_id"]

    return1 = event(
        "return1",
        "return",
        700,
        sale_id,
    )

    return2 = event(
        "return2",
        "return",
        500,
        sale_id,
    )

    first = upload([sale, return1])
    assert first.status_code in (200, 201)

    second = upload([return2])

    assert second.status_code >= 400


def test_return_after_void_is_rejected():

    sale = event("sale", "sale", 1000)
    sale_id = sale["event_id"]

    void = event(
        "void",
        "void",
        reference=sale_id,
    )

    refund = event(
        "refund",
        "return",
        500,
        sale_id,
    )

    response = upload([sale, void])
    assert response.status_code in (200, 201)

    response = upload([refund])
    assert response.status_code >= 400


def test_void_after_return_is_rejected():

    sale = event("sale", "sale", 1000)
    sale_id = sale["event_id"]

    refund = event(
        "refund",
        "return",
        500,
        sale_id,
    )

    void = event(
        "void",
        "void",
        reference=sale_id,
    )

    response = upload([sale, refund])
    assert response.status_code in (200, 201)

    response = upload([void])
    assert response.status_code >= 400


def test_cross_store_reference_is_rejected():

    sale = event("sale", "sale", 1000)

    refund = event(
        "refund",
        "return",
        500,
        sale["event_id"],
        OTHER_STORE,
    )

    response = upload([sale])
    assert response.status_code in (200, 201)

    response = upload([refund])
    assert response.status_code >= 400


def test_timezone_naive_timestamp_is_rejected():

    bad_event = event("bad-time", "sale", 1000)

    bad_event["occurred_at"] = "2026-12-09T10:30:00"

    response = upload([bad_event])

    assert response.status_code == 422

from concurrent.futures import ThreadPoolExecutor


def test_concurrent_returns_cannot_exceed_sale_amount():
    sale = event("sale-concurrent-return", "sale", 1000)
    sale_id = sale["event_id"]

    sale_response = upload([sale])
    assert sale_response.status_code == 200

    return_a = event(
        "return-concurrent-a",
        "return",
        700,
        sale_id
    )

    return_b = event(
        "return-concurrent-b",
        "return",
        500,
        sale_id
    )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(upload, [return_a]),
            executor.submit(upload, [return_b])
        ]

        responses = [future.result() for future in futures]

    statuses = [response.status_code for response in responses]

    assert statuses.count(200) == 1
    assert statuses.count(400) == 1

from concurrent.futures import ThreadPoolExecutor


def test_concurrent_voids_allow_only_one_void():
    sale = event("sale-concurrent-void", "sale", 1000)
    sale_id = sale["event_id"]

    sale_response = upload([sale])
    assert sale_response.status_code == 200

    void_a = event(
        "void-concurrent-a",
        "void",
        None,
        sale_id
    )

    void_b = event(
        "void-concurrent-b",
        "void",
        None,
        sale_id
    )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(upload, [void_a]),
            executor.submit(upload, [void_b])
        ]

        responses = [future.result() for future in futures]

    statuses = [response.status_code for response in responses]

    assert statuses.count(200) == 1
    assert statuses.count(400) == 1
