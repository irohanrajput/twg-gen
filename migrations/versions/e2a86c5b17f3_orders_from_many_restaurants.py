"""orders from many restaurants

Revision ID: e2a86c5b17f3
Revises: b7d4e1f92c60
Create Date: 2026-12-27 22:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'e2a86c5b17f3'
down_revision: Union[str, Sequence[str], None] = 'b7d4e1f92c60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('order_items', sa.Column('restaurant_name', sa.String(), nullable=True))
    op.execute("""
        UPDATE order_items SET restaurant_name = restaurants.name
        FROM orders JOIN restaurants ON restaurants.id = orders.restaurant_id
        WHERE orders.id = order_items.order_id
    """)
    op.alter_column('order_items', 'restaurant_name', nullable=False)
    op.drop_column('orders', 'restaurant_id')


def downgrade() -> None:
    op.add_column('orders', sa.Column('restaurant_id', sa.String(), nullable=True))
    op.execute("""
        UPDATE orders SET restaurant_id = (
            SELECT min(dishes.restaurant_id)
            FROM order_items JOIN dishes ON dishes.id = order_items.dish_id
            WHERE order_items.order_id = orders.id
        )
    """)
    op.alter_column('orders', 'restaurant_id', nullable=False)
    op.create_foreign_key('orders_restaurant_id_fkey', 'orders', 'restaurants', ['restaurant_id'], ['id'])
    op.drop_column('order_items', 'restaurant_name')
