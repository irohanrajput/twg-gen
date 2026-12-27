"""guest conversations

Revision ID: b7d4e1f92c60
Revises: 8c3e2f6a91d4
Create Date: 2026-12-27 22:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'b7d4e1f92c60'
down_revision: Union[str, Sequence[str], None] = '8c3e2f6a91d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('conversations', sa.Column('is_guest', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    op.drop_column('conversations', 'is_guest')
