import uuid

from sqlalchemy import String, ForeignKey, DateTime, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.databases.connection import Base


class PendingReference(Base):
    __tablename__ = "pending_references"

    __table_args__ = (
        UniqueConstraint(
            "event_id", name="uq_pending_reference_event"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    event_id: Mapped[str] = mapped_column(
        ForeignKey("events.event_id"), nullable=False
    )

    reference_event_id: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )