
from sqlalchemy import select, func

from app.databases.connection import SessionLocal
from app.models import Event, LedgerEntry, PendingReference, DailyTotal


def main():
    with SessionLocal() as db:

        print("\n===== LEVEL 1 DATABASE AUDIT =====")

        total_events = db.scalar(
            select(func.count()).select_from(Event)
        )

        applied = db.scalar(
            select(func.count()).select_from(Event)
            .where(Event.processing_status == "applied")
        )

        parked = db.scalar(
            select(func.count()).select_from(Event)
            .where(Event.processing_status == "parked")
        )

        pending = db.scalar(
            select(func.count()).select_from(PendingReference)
        )

        ledger_count = db.scalar(
            select(func.count()).select_from(LedgerEntry)
        )

        print("Total events:", total_events)
        print("Applied events:", applied)
        print("Parked events:", parked)
        print("Pending references:", pending)
        print("Ledger entries:", ledger_count)

        print("\n===== ORPHAN REFERENCE CHECK =====")

        unresolved = db.execute(
            select(
                PendingReference.event_id,
                PendingReference.reference_event_id
            )
        ).all()

        for event_id, reference_id in unresolved[:20]:
            print(event_id, "->", reference_id)

        print("\n===== LEDGER / DAILY TOTAL CHECK =====")

        ledger_totals = db.execute(
            select(
                LedgerEntry.store_id,
                LedgerEntry.business_date,
                func.sum(LedgerEntry.amount_minor)
            ).group_by(
                LedgerEntry.store_id,
                LedgerEntry.business_date
            )
        ).all()

        daily_totals = db.execute(
            select(
                DailyTotal.store_id,
                DailyTotal.business_date,
                DailyTotal.net_total_minor
            )
        ).all()

        expected = {
            (store, day): total
            for store, day, total in ledger_totals
        }

        actual = {
            (store, day): total
            for store, day, total in daily_totals
        }

        mismatches = []

        for key in set(expected) | set(actual):
            if expected.get(key, 0) != actual.get(key, 0):
                mismatches.append(
                    (key, expected.get(key, 0), actual.get(key, 0))
                )

        print("Ledger groups:", len(expected))
        print("Daily total groups:", len(actual))
        print("Mismatches:", len(mismatches))

        for mismatch in mismatches[:20]:
            print(mismatch)

        print("\n===== AUDIT RESULT =====")

        if mismatches:
            print("FAILED: Daily totals do not match ledger.")
        elif pending:
            print("WARNING: Pending references remain.")
        else:
            print("PASSED: Ledger and daily totals are consistent.")


if __name__ == "__main__":
    main()
