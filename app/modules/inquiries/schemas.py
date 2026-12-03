from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.inquiries.models import InquiryType


class InquiryBase(BaseModel):
    flat_id: UUID
    inquiry_type: InquiryType
    offered_price: Decimal | None = Field(default=None, gt=0)
    preferred_visit_date: datetime | None = None
    message: str = Field(default="", max_length=2000)


class InquiryCreate(InquiryBase):
    user_id: UUID


class InquiryUpdate(BaseModel):
    inquiry_type: InquiryType | None = None
    offered_price: Decimal | None = Field(default=None, gt=0)
    preferred_visit_date: datetime | None = None
    message: str | None = Field(default=None, max_length=2000)


class InquiryRead(InquiryBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


class InquiryFilters(BaseModel):
    user_id: UUID | None = None
    flat_id: UUID | None = None
    inquiry_type: InquiryType | None = None
    sort: Literal["newest", "oldest", "price_asc", "price_desc"] = "newest"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class InquiryListResponse(BaseModel):
    items: list[InquiryRead]
    total: int
    page: int
    page_size: int
    total_pages: int