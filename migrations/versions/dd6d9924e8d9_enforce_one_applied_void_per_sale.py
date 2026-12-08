"""enforce one applied void per sale

Revision ID: dd6d9924e8d9
Revises: ee47c9b3da1f
Create Date: 2026-12-09 02:28:07.114582

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dd6d9924e8d9'
down_revision: Union[str, Sequence[str], None] = 'ee47c9b3da1f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


from alembic import op
import sqlalchemy as sa


def upgrade():
    op.create_index(
        "uq_one_applied_void_per_sale",
        "events",
        ["reference_event_id"],
        unique=True,
        postgresql_where=sa.text(
            "event_type = 'void' AND processing_status = 'applied'"
        ),
    )


def downgrade():
    op.drop_index(
        "uq_one_applied_void_per_sale",
        table_name="events",
    )
