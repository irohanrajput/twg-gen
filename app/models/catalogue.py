from datetime import time

from sqlalchemy import ARRAY, CheckConstraint, Column, ForeignKey, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import VegType
from app.core.db import Base

dish_allergens = Table(
    "dish_allergens",
    Base.metadata,
    Column("dish_id", ForeignKey("dishes.id", ondelete="CASCADE"), primary_key=True),
    Column("allergen_code", ForeignKey("allergens.code"), primary_key=True),
)


class Allergen(Base):
    __tablename__ = "allergens"

    code: Mapped[str] = mapped_column(primary_key=True)
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str]
    cuisine: Mapped[str]
    description: Mapped[str]  # untrusted: may contain prompt injections
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    opens_at: Mapped[time]
    closes_at: Mapped[time]
    is_open: Mapped[bool]
    price_band: Mapped[int]


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint(
            f"veg_type IN {tuple(veg_type.value for veg_type in VegType)}",
            name="dish_veg_type_valid",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    restaurant: Mapped[Restaurant] = relationship()
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    price: Mapped[int]  # whole rupees
    prep_minutes: Mapped[int]
    rating: Mapped[float]
    allergens: Mapped[list[Allergen]] = relationship(
        secondary=dish_allergens, order_by=Allergen.code
    )
    
