
import asyncio
import time
from uuid import uuid4

import httpx

BASE_URL = "http://127.0.0.1:8000"
QUERY_RATE = 50
DURATION_SECONDS = 10
TOTAL_QUERIES = QUERY_RATE * DURATION_SECONDS


async def query_worker(client, start_time, index):
    scheduled_time = start_time + index / QUERY_RATE

    await asyncio.sleep(max(0, scheduled_time - time.monotonic()))

    response = await client.get(
        f"{BASE_URL}/api/v1/events/daily-totals",
        params={
            "store_id": "STORE-001",
            "start_date": "2026-12-07",
            "end_date": "2026-12-09"
        }
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Query failed: {response.status_code} {response.text}"
        )


async def ingestion_worker(client):
    for batch_number in range(10):
        events = []

        for index in range(100):
            events.append({
                "event_id": f"query-load-{uuid4()}",
                "store_id": "STORE-001",
                "terminal_id": "QUERY-LOAD",
                "event_type": "sale",
                "occurred_at": "2026-12-08T16:00:00+05:30",
                "amount_minor": 100,
                "payload": {}
            })

        response = await client.post(
            f"{BASE_URL}/api/v1/events/batch",
            json={"events": events}
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Ingestion failed: {response.status_code} "
                f"{response.text}"
            )


async def main():
    async with httpx.AsyncClient(timeout=60) as client:
        start_time = time.monotonic()

        query_tasks = [
            query_worker(client, start_time, i)
            for i in range(TOTAL_QUERIES)
        ]

        await asyncio.gather(
            ingestion_worker(client),
            *query_tasks
        )

    elapsed = time.monotonic() - start_time

    print("QUERY + INGESTION TEST PASSED")
    print(f"Queries: {TOTAL_QUERIES}")
    print(f"Target query rate: {QUERY_RATE}/second")
    print(f"Elapsed time: {elapsed:.2f} seconds")
    print("Ingestion batches: 10")


if __name__ == "__main__":
    asyncio.run(main())
