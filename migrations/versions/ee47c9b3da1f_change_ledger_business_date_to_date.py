"""change ledger business date to date

Revision ID: ee47c9b3da1f
Revises: da893bba2a5c
Create Date: 2026-12-08 20:46:18.007674

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'ee47c9b3da1f'
down_revision: Union[str, Sequence[str], None] = 'da893bba2a5c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.alter_column(
        "ledger_entries",
        "business_date",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        type_=sa.Date(),
        existing_nullable=False,
        postgresql_using="business_date::date"
    )


def downgrade() -> None:
    op.alter_column(
        "ledger_entries",
        "business_date",
        existing_type=sa.Date(),
        type_=postgresql.TIMESTAMP(timezone=True),
        existing_nullable=False,
        postgresql_using="business_date::timestamp with time zone"
    )

