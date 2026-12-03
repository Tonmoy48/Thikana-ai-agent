import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimeStampMixin


class InquiryType(str, enum.Enum):
    VISIT = "visit"
    BUY = "buy"
    RENT = "rent"
    QUESTION = "question"


class Inquiry(Base, TimeStampMixin):
    __tablename__ = "inquiries"
    __table_args__ = (
        CheckConstraint(
            "offered_price IS NULL OR offered_price > 0",
            name="offered_price_positive",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    flat_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("flats.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    inquiry_type: Mapped[InquiryType] = mapped_column(
        Enum(
            InquiryType,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        index=True,
    )
    offered_price: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    preferred_visit_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    message: Mapped[str] = mapped_column(Text, default="", server_default="")