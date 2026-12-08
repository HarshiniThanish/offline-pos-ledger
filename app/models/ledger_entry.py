from sqlalchemy import String, Integer, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import uuid

from app.databases.connection import Base


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    __table_args__ = (
        UniqueConstraint("event_id", name="uq_ledger_event"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    event_id: Mapped[str] = mapped_column(
        ForeignKey("events.event_id"), nullable=False
    )

    store_id: Mapped[str] = mapped_column(
        ForeignKey("stores.id"), nullable=False
    )

    business_date: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )