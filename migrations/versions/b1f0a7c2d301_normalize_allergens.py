"""normalize allergens

Revision ID: b1f0a7c2d301
Revises: e4551e948013
Create Date: 2026-12-27 06:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b1f0a7c2d301'
down_revision: Union[str, Sequence[str], None] = 'e4551e948013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ALLERGENS_VALID = "allergens <@ ARRAY['peanut','tree_nut','dairy','gluten','soy','egg','shellfish']"


def upgrade() -> None:
    op.create_table('allergens',
    sa.Column('code', sa.String(), nullable=False),
    sa.Column('aliases', sa.ARRAY(sa.Text()), server_default='{}', nullable=False),
    sa.PrimaryKeyConstraint('code')
    )
    op.create_table('dish_allergens',
    sa.Column('dish_id', sa.String(), nullable=False),
    sa.Column('allergen_code', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['dish_id'], ['dishes.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['allergen_code'], ['allergens.code'], ),
    sa.PrimaryKeyConstraint('dish_id', 'allergen_code')
    )
    op.create_table('profile_allergens',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('allergen_code', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['profiles.user_id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['allergen_code'], ['allergens.code'], ),
    sa.PrimaryKeyConstraint('user_id', 'allergen_code')
    )
    op.execute("""
        INSERT INTO allergens (code)
        SELECT unnest(allergens) FROM dishes
        UNION
        SELECT unnest(allergens) FROM profiles
    """)
    op.execute("""
        INSERT INTO dish_allergens (dish_id, allergen_code)
        SELECT DISTINCT id, unnest(allergens) FROM dishes
    """)
    op.execute("""
        INSERT INTO profile_allergens (user_id, allergen_code)
        SELECT DISTINCT user_id, unnest(allergens) FROM profiles
    """)
    op.drop_column('dishes', 'allergens')
    op.drop_column('profiles', 'allergens')


def downgrade() -> None:
    op.add_column('dishes', sa.Column('allergens', sa.ARRAY(sa.Text()), server_default='{}', nullable=False))
    op.add_column('profiles', sa.Column('allergens', sa.ARRAY(sa.Text()), server_default='{}', nullable=False))
    op.execute("""
        UPDATE dishes SET allergens = ARRAY(
            SELECT allergen_code::text FROM dish_allergens
            WHERE dish_id = dishes.id ORDER BY allergen_code
        )
    """)
    op.execute("""
        UPDATE profiles SET allergens = ARRAY(
            SELECT allergen_code::text FROM profile_allergens
            WHERE user_id = profiles.user_id ORDER BY allergen_code
        )
    """)
    op.alter_column('dishes', 'allergens', server_default=None)
    op.alter_column('profiles', 'allergens', server_default=None)
    op.create_check_constraint('dish_allergens_valid', 'dishes', ALLERGENS_VALID)
    op.create_check_constraint('profile_allergens_valid', 'profiles', ALLERGENS_VALID)
    op.drop_table('profile_allergens')
    op.drop_table('dish_allergens')
    op.drop_table('allergens')
