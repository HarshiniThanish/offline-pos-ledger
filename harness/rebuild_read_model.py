
import hashlib
from collections import defaultdict
from zoneinfo import ZoneInfo

from sqlalchemy import select, delete, func

from app.databases.connection import SessionLocal
from app.models import Event, Store, LedgerEntry, DailyTotal


def calculate_hash(db):
    rows = db.execute(
        select(
            DailyTotal.store_id,
            DailyTotal.business_date,
            DailyTotal.net_total_minor,
        ).order_by(
            DailyTotal.store_id,
            DailyTotal.business_date,
        )
    ).all()

    canonical = "\n".join(
        f"{store_id}|{business_date.isoformat()}|{total}"
        for store_id, business_date, total in rows
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def calculate_business_date(event, store_timezones):
    timezone = store_timezones.get(event.store_id)

    if timezone is None:
        raise ValueError(
            f"Missing timezone for store {event.store_id}"
        )

    if (
        event.occurred_at.tzinfo is None
        or event.occurred_at.utcoffset() is None
    ):
        raise ValueError(
            f"Naive timestamp in event {event.event_id}"
        )

    return event.occurred_at.astimezone(timezone).date()


def rebuild_totals(db):

    stores = db.scalars(
        select(Store)
    ).all()

    store_timezones = {
        store.id: ZoneInfo(store.timezone)
        for store in stores
    }

    events = db.scalars(
        select(Event)
        .where(Event.processing_status == "applied")
        .order_by(Event.received_at, Event.event_id)
    ).all()

    totals = defaultdict(int)
    sales = {}
    pending = defaultdict(list)
    returned_amounts = defaultdict(int)
    voided_sales = set()

    def add_total(event, amount):
        business_date = calculate_business_date(
            event,
            store_timezones,
        )

        key = (event.store_id, business_date)
        totals[key] += amount

    def apply_reference(event, sale):

        if event.store_id != sale.store_id:
            raise ValueError(
                f"Cross-store reference: {event.event_id}"
            )

        if sale.event_id in voided_sales:
            raise ValueError(
                f"Reference to voided sale: {event.event_id}"
            )

        if event.event_type == "return":

            amount = event.amount_minor

            if amount is None or amount <= 0:
                raise ValueError(
                    f"Invalid return amount: {event.event_id}"
                )

            new_returned_amount = (
                returned_amounts[sale.event_id] + amount
            )

            if new_returned_amount > sale.amount_minor:
                raise ValueError(
                    f"Excessive returns for sale {sale.event_id}"
                )

            returned_amounts[sale.event_id] = (
                new_returned_amount
            )

            add_total(event, -amount)

        elif event.event_type == "void":

            if returned_amounts[sale.event_id] > 0:
                raise ValueError(
                    f"Void after return for sale {sale.event_id}"
                )

            if sale.event_id in voided_sales:
                raise ValueError(
                    f"Multiple voids for sale {sale.event_id}"
                )

            voided_sales.add(sale.event_id)
            add_total(event, -sale.amount_minor)

    for event in events:

        if event.event_type == "sale":

            sales[event.event_id] = event
            add_total(event, event.amount_minor)

            waiting_events = pending.pop(
                event.event_id,
                [],
            )

            for waiting_event in waiting_events:
                apply_reference(waiting_event, event)

        elif event.event_type in ("return", "void"):

            sale = sales.get(event.reference_event_id)

            if sale is None:
                pending[event.reference_event_id].append(
                    event
                )
            else:
                apply_reference(event, sale)

    if pending:
        raise RuntimeError(
            f"Applied events contain unresolved references: "
            f"{len(pending)}"
        )

    return totals, len(events)


def get_ledger_totals(db):

    rows = db.execute(
        select(
            LedgerEntry.store_id,
            LedgerEntry.business_date,
            func.sum(LedgerEntry.amount_minor),
        ).group_by(
            LedgerEntry.store_id,
            LedgerEntry.business_date,
        )
    ).all()

    return {
        (store_id, business_date): int(total)
        for store_id, business_date, total in rows
    }


def main():

    with SessionLocal() as db:

        try:
            print("===== READ MODEL REBUILD =====")

            before_hash = calculate_hash(db)

            print("Before SHA-256:", before_hash)

            # Reconstruct totals from the applied event log.
            totals, event_count = rebuild_totals(db)

            # Verify replay against the existing financial ledger.
            ledger_totals = get_ledger_totals(db)

            if dict(totals) != ledger_totals:
                raise RuntimeError(
                    "Rebuilt totals do not match ledger entries"
                )

            print("Event records replayed:", event_count)
            print("Store-day groups rebuilt:", len(totals))

            # Replace only the rebuildable read model.
            db.execute(delete(DailyTotal))

            if totals:
                db.add_all([
                    DailyTotal(
                        store_id=store_id,
                        business_date=business_date,
                        net_total_minor=amount,
                    )
                    for (store_id, business_date), amount
                    in totals.items()
                ])

            db.flush()

            after_hash = calculate_hash(db)

            print("After SHA-256:", after_hash)

            if before_hash != after_hash:
                raise RuntimeError(
                    "SHA-256 mismatch after rebuild"
                )

            db.commit()

            print("\n===== REBUILD PASSED =====")
            print("Original events preserved.")
            print("Ledger entries preserved.")
            print("Daily totals reconstructed.")
            print("SHA-256 hashes are identical.")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    main()
