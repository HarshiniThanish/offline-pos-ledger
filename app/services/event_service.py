# from datetime import date
# from zoneinfo import ZoneInfo

# from sqlalchemy import select, delete
# from sqlalchemy.dialects.postgresql import insert
# from sqlalchemy.orm import Session

# from app.models import (
#     Store, Event, LedgerEntry,
#     PendingReference, DailyTotal
# )

# # Determines the stores's business date
# def get_business_date(db: Session, store_id: str, occurred_at):
#     store = db.get(Store, store_id)

#     if not store:
#         raise ValueError(f"Unknown store: {store_id}")

#     return occurred_at.astimezone(
#         ZoneInfo(store.timezone)
#     ).date()

# #Updates the daily aggregated total
# def update_daily_total(db: Session, store_id: str, business_date: date, amount: int):
#     statement = insert(DailyTotal).values(
#         store_id=store_id,
#         business_date=business_date,
#         net_total_minor=amount
#     )

#     statement = statement.on_conflict_do_update(
#         constraint="uq_daily_store_date",
#         set_={
#             "net_total_minor":
#                 DailyTotal.net_total_minor + amount
#         }
#     )

#     db.execute(statement)

# #creates the financial ledger entry
# def create_ledger_entry(db: Session, event: Event, amount: int):
#     business_date = get_business_date(
#         db, event.store_id, event.occurred_at
#     )

#     statement = insert(LedgerEntry).values(
#         event_id=event.event_id,
#         store_id=event.store_id,
#         business_date=business_date,
#         amount_minor=amount
#     )

#     result = db.execute(
#         statement.on_conflict_do_nothing(
#             constraint="uq_ledger_event"
#         ).returning(LedgerEntry.event_id)
#     )

#     if result.scalar_one_or_none():
#         update_daily_total(
#             db, event.store_id, business_date, amount
#         )

# #stores an event whose ref hasn't arrived
# def park_event(db: Session, event: Event):
#     db.add(PendingReference(
#         event_id=event.event_id,
#         reference_event_id=event.reference_event_id
#     ))

#     db.flush()

#     event.processing_status = "parked"

# #Determine how to process an incoming event
# def process_event(db: Session, event: Event):
#     if event.event_type == "sale":
#         create_ledger_entry(db, event, event.amount_minor)

#         event.processing_status = "applied"

#         pending = db.scalars(
#             select(PendingReference).where(
#                 PendingReference.reference_event_id == event.event_id
#             )
#         ).all()

#         for reference in pending:
#             related_event = db.scalar(
#                 select(Event).where(
#                     Event.event_id == reference.event_id
#                 )
#             )

#             if related_event:
#                 apply_reference(db, related_event, event)

#             db.delete(reference)

#         return

#     if event.event_type in ("return", "void"):
#         sale = db.scalar(
#             select(Event).where(
#                 Event.event_id == event.reference_event_id,
#                 Event.event_type == "sale"
#             )
#         )

#         if not sale:
#             park_event(db, event)
#             return

#         apply_reference(db, event, sale)
#         return

#     # Other event types are stored but not financially processed in Level 1.
#     event.processing_status = "applied"

# #applies a return or void against its sale
# def apply_reference(db: Session, event: Event, sale: Event):
#     if event.event_type == "return":
#         amount = -event.amount_minor
#     else:
#         amount = -sale.amount_minor

#     create_ledger_entry(db, event, amount)
#     event.processing_status = "applied"



from datetime import date
from zoneinfo import ZoneInfo

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import (
    Store,
    Event,
    LedgerEntry,
    PendingReference,
    DailyTotal,
)


def get_business_date(db: Session, store_id: str, occurred_at):
    store = db.get(Store, store_id)

    if not store:
        raise ValueError(f"Unknown store: {store_id}")

    return occurred_at.astimezone(
        ZoneInfo(store.timezone)
    ).date()


def update_daily_total(
    db: Session,
    store_id: str,
    business_date: date,
    amount: int,
):
    statement = insert(DailyTotal).values(
        store_id=store_id,
        business_date=business_date,
        net_total_minor=amount,
    )

    statement = statement.on_conflict_do_update(
        constraint="uq_daily_store_date",
        set_={
            "net_total_minor":
                DailyTotal.net_total_minor + amount
        },
    )

    db.execute(statement)


def create_ledger_entry(
    db: Session,
    event: Event,
    amount: int,
):
    business_date = get_business_date(
        db,
        event.store_id,
        event.occurred_at,
    )

    statement = insert(LedgerEntry).values(
        event_id=event.event_id,
        store_id=event.store_id,
        business_date=business_date,
        amount_minor=amount,
    )

    result = db.execute(
        statement
        .on_conflict_do_nothing(
            constraint="uq_ledger_event"
        )
        .returning(LedgerEntry.event_id)
    )

    inserted = result.scalar_one_or_none()

    if inserted:
        update_daily_total(
            db,
            event.store_id,
            business_date,
            amount,
        )

    return inserted is not None


def park_event(db: Session, event: Event):
    existing = db.scalar(
        select(PendingReference).where(
            PendingReference.event_id == event.event_id
        )
    )

    if not existing:
        db.add(
            PendingReference(
                event_id=event.event_id,
                reference_event_id=event.reference_event_id,
            )
        )
        db.flush()

    event.processing_status = "parked"


def get_applied_sale(
    db: Session,
    reference_event_id: str,
):
    return db.scalar(
        select(Event)
        .where(
            Event.event_id == reference_event_id,
            Event.event_type == "sale",
            Event.processing_status == "applied",
        )
        .with_for_update()
    )


def get_applied_return_amount(
    db: Session,
    sale_event_id: str,
):
    result = db.execute(
        select(
            func.coalesce(
                func.sum(-LedgerEntry.amount_minor),
                0,
            )
        )
        .join(
            Event,
            Event.event_id == LedgerEntry.event_id,
        )
        .where(
            Event.event_type == "return",
            Event.reference_event_id == sale_event_id,
        )
    )

    return int(result.scalar_one())


def has_applied_event(
    db: Session,
    sale_event_id: str,
    event_type: str,
):
    result = db.execute(
        select(LedgerEntry.event_id)
        .join(
            Event,
            Event.event_id == LedgerEntry.event_id,
        )
        .where(
            Event.reference_event_id == sale_event_id,
            Event.event_type == event_type,
        )
        .limit(1)
    )

    return result.scalar_one_or_none() is not None


def apply_reference(
    db: Session,
    event: Event,
    sale: Event,
):
    # Both events must belong to the same store.
    if event.store_id != sale.store_id:
        raise ValueError(
            "Referenced sale belongs to another store"
        )

    # A sale cannot be returned after it has been voided.
    if has_applied_event(
        db,
        sale.event_id,
        "void",
    ):
        raise ValueError(
            "Cannot return a sale that has already been voided"
        )

    if event.event_type == "return":

        if event.amount_minor is None or event.amount_minor <= 0:
            raise ValueError(
                "Return amount must be greater than zero"
            )

        already_returned = get_applied_return_amount(
            db,
            sale.event_id,
        )

        total_after_return = (
            already_returned + event.amount_minor
        )

        if total_after_return > sale.amount_minor:
            raise ValueError(
                "Cumulative returns exceed original sale amount"
            )

        create_ledger_entry(
            db,
            event,
            -event.amount_minor,
        )

    elif event.event_type == "void":

        if has_applied_event(
            db,
            sale.event_id,
            "void",
        ):
            raise ValueError(
                "Sale has already been voided"
            )

        returned_amount = get_applied_return_amount(
            db,
            sale.event_id,
        )

        if returned_amount > 0:
            raise ValueError(
                "Cannot void a sale with existing returns"
            )

        create_ledger_entry(
            db,
            event,
            -sale.amount_minor,
        )

    event.processing_status = "applied"


def process_event(db: Session, event: Event):

    if event.event_type == "sale":

        create_ledger_entry(
            db,
            event,
            event.amount_minor,
        )

        event.processing_status = "applied"
        db.flush()

        pending = db.scalars(
            select(PendingReference).where(
                PendingReference.reference_event_id
                == event.event_id
            )
        ).all()

        for reference in pending:

            related_event = db.scalar(
                select(Event).where(
                    Event.event_id == reference.event_id
                )
            )

            if not related_event:
                continue

            try:
                apply_reference(
                    db,
                    related_event,
                    event,
                )

                db.delete(reference)

            except ValueError:
                # Keep invalid previously parked references
                # for manual review. Do not reject the sale.
                continue

        return

    if event.event_type in ("return", "void"):

        sale = get_applied_sale(
            db,
            event.reference_event_id,
        )

        if not sale:
            park_event(db, event)
            return

        apply_reference(
            db,
            event,
            sale,
        )

        return

    # Gift card and loyalty processing are implemented
    # in later assessment levels.
    event.processing_status = "applied"
