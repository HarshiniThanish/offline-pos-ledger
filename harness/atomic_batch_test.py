
import asyncio
import time
from uuid import uuid4

import httpx


INGEST_URL = "http://127.0.0.1:8000"
QUERY_URL = "http://127.0.0.1:8001"

STORE_ID = "STORE-001"
BATCH_SIZE = 1000
AMOUNT_MINOR = 100

QUERY_PARAMS = {
    "store_id": STORE_ID,
    "start_date": "2026-12-07",
    "end_date": "2026-12-09",
}


async def read_total(client):
    response = await client.get(
        f"{QUERY_URL}/api/v1/events/daily-totals",
        params=QUERY_PARAMS,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Read failed: {response.status_code} {response.text}"
        )

    rows = response.json()

    return sum(
        row["net_total_minor"]
        for row in rows
    )


async def poll_totals(client, ingestion_done, observed):

    while not ingestion_done.is_set():

        total = await read_total(client)
        observed.add(total)

        await asyncio.sleep(0.002)

    # Continue reading after ingestion commits.
    for _ in range(10):
        total = await read_total(client)
        observed.add(total)
        await asyncio.sleep(0.01)


async def upload_batch(client):

    events = []

    for _ in range(BATCH_SIZE):
        events.append({
            "event_id": f"atomic-test-{uuid4()}",
            "store_id": STORE_ID,
            "terminal_id": "ATOMIC-TEST-TERMINAL",
            "event_type": "sale",
            "occurred_at": "2026-12-08T16:00:00+05:30",
            "amount_minor": AMOUNT_MINOR,
            "payload": {},
        })

    response = await client.post(
        f"{INGEST_URL}/api/v1/events/batch",
        json={"events": events},
        timeout=120,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Batch ingestion failed: "
            f"{response.status_code} {response.text}"
        )

    result = response.json()

    if result["inserted"] != BATCH_SIZE:
        raise AssertionError(
            f"Expected {BATCH_SIZE} inserted events, "
            f"got {result['inserted']}"
        )

    return result


async def main():

    async with httpx.AsyncClient(timeout=60) as client:

        baseline = await read_total(client)

        expected_final = (
            baseline + BATCH_SIZE * AMOUNT_MINOR
        )

        observed = {baseline}
        ingestion_done = asyncio.Event()

        print("===== ATOMIC BATCH VISIBILITY TEST =====")
        print("Baseline total:", baseline)
        print("Expected final total:", expected_final)

        poll_task = asyncio.create_task(
            poll_totals(
                client,
                ingestion_done,
                observed,
            )
        )

        # Give the reader time to begin polling.
        await asyncio.sleep(0.1)

        start = time.monotonic()

        try:
            result = await upload_batch(client)
        finally:
            ingestion_done.set()

        ingestion_elapsed = time.monotonic() - start

        await poll_task

        print("Inserted events:", result["inserted"])
        print("Duplicates:", result["duplicates"])
        print("Ingestion duration:", round(ingestion_elapsed, 2), "seconds")
        print("Distinct totals observed:", sorted(observed))

        allowed_totals = {
            baseline,
            expected_final,
        }

        unexpected = observed - allowed_totals

        if unexpected:
            raise AssertionError(
                f"PARTIAL BATCH VISIBILITY DETECTED: {unexpected}"
            )

        final_total = await read_total(client)

        if final_total != expected_final:
            raise AssertionError(
                f"Final total mismatch. "
                f"Expected {expected_final}, got {final_total}"
            )

        print("\nATOMIC BATCH VISIBILITY TEST PASSED")
        print("No partial batch totals were observed.")
        print("Final total matches the expected amount.")


if __name__ == "__main__":
    asyncio.run(main())
