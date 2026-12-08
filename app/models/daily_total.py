from sqlalchemy import String, Integer, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.databases.connection import Base


class DailyTotal(Base):
    __tablename__ = "daily_totals"

    __table_args__ = (
        UniqueConstraint(
            "store_id", "business_date",
            name="uq_daily_store_date"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    store_id: Mapped[str] = mapped_column(
        ForeignKey("stores.id"), nullable=False
    )

    business_date: Mapped[Date] = mapped_column(Date, nullable=False)

    net_total_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )