from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.databases.connection import Base


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="UTC"
    )