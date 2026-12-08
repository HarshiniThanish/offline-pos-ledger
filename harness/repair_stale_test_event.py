from sqlalchemy import select

from app.databases.connection import SessionLocal
from app.models import Event, PendingReference, LedgerEntry
from app.services.event_service import apply_reference


with SessionLocal() as db:
    ret = db.scalar(
        select(Event).where(Event.event_id == "return-001")
    )

    sale = db.scalar(
        select(Event).where(Event.event_id == "sale-002")
    )

    pending = db.scalar(
        select(PendingReference).where(
            PendingReference.event_id == "return-001"
        )
    )

    if not ret or not sale or not pending:
        raise RuntimeError("Expected test records not found. Stopping.")

    if (
        sale.event_type != "sale"
        or ret.reference_event_id != sale.event_id
        or ret.store_id != sale.store_id
        or ret.processing_status != "parked"
    ):
        raise RuntimeError("Reference validation failed. Stopping.")

    existing = db.scalar(
        select(LedgerEntry).where(
            LedgerEntry.event_id == ret.event_id
        )
    )

    if existing:
        raise RuntimeError("Return already has a ledger entry. Stopping.")

    apply_reference(db, ret, sale)
    db.delete(pending)
    db.commit()

    print("Successfully resolved return-001.")
    print("Return amount: -300 minor units")