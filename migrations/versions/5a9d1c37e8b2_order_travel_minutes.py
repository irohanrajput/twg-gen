"""order travel minutes

Revision ID: 5a9d1c37e8b2
Revises: 74c508864a2f
Create Date: 2026-12-27 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '5a9d1c37e8b2'
down_revision: Union[str, Sequence[str], None] = '74c508864a2f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('orders', sa.Column('travel_minutes', sa.Integer(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('orders', 'travel_minutes')
