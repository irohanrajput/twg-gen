"""user credentials check

Revision ID: d3f5c9e0a503
Revises: c2e4b8d9f402
Create Date: 2026-12-27 06:30:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'd3f5c9e0a503'
down_revision: Union[str, Sequence[str], None] = 'c2e4b8d9f402'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        'user_has_credentials',
        'users',
        'is_eval OR (email IS NOT NULL AND password_hash IS NOT NULL)',
    )


def downgrade() -> None:
    op.drop_constraint('user_has_credentials', 'users', type_='check')
