import enum  # noqa: I001
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import ( # RUFF did this -_-, looks ugly
    Boolean,
    CheckConstraint,
    Enum,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimeStampMixin


class ListingType(str, enum.Enum):
    SALE = "sale"
    RENT = "rent"


class FlatStatus(str, enum.Enum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    SOLD = "sold"
    RENTED = "rented"


class Flat(Base, TimeStampMixin):
    __tablename__ = "flats"
    __table_args__ = (
        CheckConstraint("price > 0", name="price_positive"),
        CheckConstraint("size_sqft > 0", name="size_positive"),
        CheckConstraint("bedrooms >= 0", name="bedrooms_non_negative"),
        CheckConstraint("bathrooms >= 0", name="bathrooms_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    location: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    size_sqft: Mapped[int] = mapped_column(Integer, nullable=False)
    bedrooms: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    bathrooms: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    floor_number: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    features: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    listing_type: Mapped[ListingType] = mapped_column(
        Enum(
            ListingType,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        index=True,
    )
    status: Mapped[FlatStatus] = mapped_column(
        Enum(
            FlatStatus,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        index=True,
    )

    @property
    def is_available(self) -> bool:
        return self.is_active and self.status == FlatStatus.AVAILABLE

