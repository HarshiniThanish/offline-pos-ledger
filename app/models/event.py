import uuid

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.databases.connection import Base


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('sale', 'return', 'void', "
            "'giftcard_redeem', 'loyalty_earn', 'loyalty_burn')",
            name="check_event_type"
        ),
        CheckConstraint(
            "processing_status IN ('pending', 'applied', 'parked')",
            name="check_processing_status"
        ),
        Index("ix_events_reference_event_id", "reference_event_id"),
        Index("ix_events_store_occurred", "store_id", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    event_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    store_id: Mapped[str] = mapped_column(
        ForeignKey("stores.id"),
        nullable=False
    )

    terminal_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    occurred_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    received_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    reference_event_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    amount_minor: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict
    )

    processing_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending"
    )