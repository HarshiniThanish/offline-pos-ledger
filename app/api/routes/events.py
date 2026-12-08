from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.databases.dependency import get_db
from app.models import Event
from app.schemas.event import BatchEventRequest
from app.services.event_service import process_event
from datetime import date
from fastapi import Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.databases.dependency import get_db
from app.models import DailyTotal

router = APIRouter(prefix="/api/v1/events", tags=["Events"])


@router.post("/batch")
def ingest_batch(
    request: BatchEventRequest,
    db: Session = Depends(get_db)
):
    inserted = []
    duplicates = 0

    try:
        for item in request.events:
            statement = insert(Event).values(
                event_id=item.event_id,
                store_id=item.store_id,
                terminal_id=item.terminal_id,
                event_type=item.event_type,
                occurred_at=item.occurred_at,
                reference_event_id=item.reference_event_id,
                amount_minor=item.amount_minor,
                payload=item.payload,
                processing_status="pending"
            )

            result = db.execute(
                statement.on_conflict_do_nothing(
                    index_elements=["event_id"]
                ).returning(Event.event_id)
            )

            event_id = result.scalar_one_or_none()

            if event_id is None:
                duplicates += 1
                continue

            inserted.append(event_id)

            event = db.scalar(
                select(Event).where(Event.event_id == event_id)
            )

            process_event(db, event)

        db.commit()

        return {
            "received": len(request.events),
            "inserted": len(inserted),
            "duplicates": duplicates,
            "inserted_event_ids": inserted
        }

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

@router.get("/daily-totals")
def get_daily_totals(
    store_id: str,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db)
):
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be after end_date"
        )

    rows = db.scalars(
        select(DailyTotal)
        .where(
            DailyTotal.store_id == store_id,
            DailyTotal.business_date >= start_date,
            DailyTotal.business_date <= end_date
        )
        .order_by(DailyTotal.business_date)
    ).all()

    return [
        {
            "business_date": row.business_date,
            "net_total_minor": row.net_total_minor
        }
        for row in rows
    ]