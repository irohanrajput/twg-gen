"""likes and dish counts

Revision ID: 8c3e2f6a91d4
Revises: 5a9d1c37e8b2
Create Date: 2026-12-27 22:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '8c3e2f6a91d4'
down_revision: Union[str, Sequence[str], None] = '5a9d1c37e8b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('profiles', sa.Column('likes', sa.String(), nullable=True))
    op.create_table('dish_counts',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('dish_id', sa.String(), nullable=False),
    sa.Column('order_count', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['dish_id'], ['dishes.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'dish_id')
    )
    op.execute("""
        INSERT INTO dish_counts (user_id, dish_id, order_count)
        SELECT orders.user_id, order_items.dish_id, count(*)
        FROM orders JOIN order_items ON order_items.order_id = orders.id
        WHERE orders.status <> 'CANCELLED'
        GROUP BY orders.user_id, order_items.dish_id
    """)


def downgrade() -> None:
    op.drop_table('dish_counts')
    op.drop_column('profiles', 'likes')
