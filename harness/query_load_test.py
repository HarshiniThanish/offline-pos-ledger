
# import asyncio
# import time
# from uuid import uuid4

# import httpx

# BASE_URL = "http://127.0.0.1:8000"
# QUERY_RATE = 50
# DURATION_SECONDS = 10
# TOTAL_QUERIES = QUERY_RATE * DURATION_SECONDS


# async def query_worker(client, start_time, index):
#     scheduled_time = start_time + index / QUERY_RATE

#     await asyncio.sleep(max(0, scheduled_time - time.monotonic()))

#     response = await client.get(
#         f"{BASE_URL}/api/v1/events/daily-totals",
#         params={
#             "store_id": "STORE-001",
#             "start_date": "2026-12-07",
#             "end_date": "2026-12-09"
#         }
#     )

#     if response.status_code != 200:
#         raise RuntimeError(
#             f"Query failed: {response.status_code} {response.text}"
#         )


# async def ingestion_worker(client):
#     for batch_number in range(10):
#         events = []

#         for index in range(100):
#             events.append({
#                 "event_id": f"query-load-{uuid4()}",
#                 "store_id": "STORE-001",
#                 "terminal_id": "QUERY-LOAD",
#                 "event_type": "sale",
#                 "occurred_at": "2026-12-08T16:00:00+05:30",
#                 "amount_minor": 100,
#                 "payload": {}
#             })

#         response = await client.post(
#             f"{BASE_URL}/api/v1/events/batch",
#             json={"events": events}
#         )

#         if response.status_code != 200:
#             raise RuntimeError(
#                 f"Ingestion failed: {response.status_code} "
#                 f"{response.text}"
#             )


# async def main():
#     async with httpx.AsyncClient(timeout=60) as client:
#         start_time = time.monotonic()

#         query_tasks = [
#             query_worker(client, start_time, i)
#             for i in range(TOTAL_QUERIES)
#         ]

#         await asyncio.gather(
#             ingestion_worker(client),
#             *query_tasks
#         )

#     elapsed = time.monotonic() - start_time

#     print("QUERY + INGESTION TEST PASSED")
#     print(f"Queries: {TOTAL_QUERIES}")
#     print(f"Target query rate: {QUERY_RATE}/second")
#     print(f"Elapsed time: {elapsed:.2f} seconds")
#     print("Ingestion batches: 10")


# if __name__ == "__main__":
#     asyncio.run(main())


import asyncio
import time
import statistics
from uuid import uuid4

import httpx


BASE_URLS = [
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8001",
]

QUERY_RATE = 50
DURATION_SECONDS = 10
TOTAL_QUERIES = QUERY_RATE * DURATION_SECONDS

QUERY_PARAMS = {
    "store_id": "STORE-001",
    "start_date": "2026-12-07",
    "end_date": "2026-12-09",
}


async def query_worker(client, start_time, index):

    scheduled_time = start_time + index / QUERY_RATE

    await asyncio.sleep(
        max(0, scheduled_time - time.monotonic())
    )

    base_url = BASE_URLS[index % len(BASE_URLS)]

    request_started = time.monotonic()

    response = await client.get(
        f"{base_url}/api/v1/events/daily-totals",
        params=QUERY_PARAMS,
    )

    completed = time.monotonic()

    if response.status_code != 200:
        raise RuntimeError(
            f"Query failed: {response.status_code} "
            f"{response.text}"
        )

    return {
        "started": request_started,
        "completed": completed,
        "latency": completed - request_started,
        "replica": base_url,
    }


async def ingestion_worker(client):

    ingestion_start = time.monotonic()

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
                "payload": {},
            })

        base_url = BASE_URLS[
            batch_number % len(BASE_URLS)
        ]

        response = await client.post(
            f"{base_url}/api/v1/events/batch",
            json={"events": events},
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Ingestion failed: {response.status_code} "
                f"{response.text}"
            )

    return time.monotonic() - ingestion_start


async def main():

    limits = httpx.Limits(
        max_connections=200,
        max_keepalive_connections=100,
    )

    async with httpx.AsyncClient(
        timeout=60,
        limits=limits,
    ) as client:

        start_time = time.monotonic()

        query_tasks = [
            query_worker(client, start_time, index)
            for index in range(TOTAL_QUERIES)
        ]

        ingestion_task = ingestion_worker(client)

        results = await asyncio.gather(
            ingestion_task,
            *query_tasks,
        )

    ingestion_elapsed = results[0]
    query_results = results[1:]

    first_start = min(
        result["started"] for result in query_results
    )

    last_completion = max(
        result["completed"] for result in query_results
    )

    actual_elapsed = last_completion - first_start

    latencies = [
        result["latency"]
        for result in query_results
    ]

    sorted_latencies = sorted(latencies)

    p95_index = int(0.95 * len(sorted_latencies)) - 1
    p95_latency = sorted_latencies[p95_index]

    actual_qps = len(query_results) / actual_elapsed

    replica_8000 = sum(
        result["replica"] == BASE_URLS[0]
        for result in query_results
    )

    replica_8001 = sum(
        result["replica"] == BASE_URLS[1]
        for result in query_results
    )

    print("\n===== QUERY + INGESTION TEST =====")

    print(f"Successful queries: {len(query_results)}")
    print(f"Scheduled query rate: {QUERY_RATE}/second")
    print(f"Actual completed throughput: {actual_qps:.2f}/second")
    print(f"Query measurement window: {actual_elapsed:.2f} seconds")
    print(f"Average latency: {statistics.mean(latencies) * 1000:.2f} ms")
    print(f"P95 latency: {p95_latency * 1000:.2f} ms")

    print(f"Replica 8000 queries: {replica_8000}")
    print(f"Replica 8001 queries: {replica_8001}")

    print(f"Ingestion batches: 10")
    print(f"Events ingested: 1000")
    print(f"Ingestion duration: {ingestion_elapsed:.2f} seconds")

    if len(query_results) != TOTAL_QUERIES:
        raise AssertionError("Some queries were not completed")

    if replica_8000 == 0 or replica_8001 == 0:
        raise AssertionError("Both replicas were not exercised")

    print("\nQUERY + INGESTION TEST COMPLETED")


if __name__ == "__main__":
    asyncio.run(main())

