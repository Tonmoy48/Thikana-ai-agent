from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SortOption(StrEnum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    SIZE_DESC = "size_desc"
    TITLE = "title"


class ListingType(StrEnum):
    SALE = "sale"
    RENT = "rent"


class FlatStatus(StrEnum):
    AVAILABLE = "available"
    SOLD = "sold"
    RESERVED = "reserved"
    RENTED = "rented"


class FlatBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    location: str = Field(..., min_length=2, max_length=120)
    listing_type: ListingType
    status: FlatStatus = FlatStatus.AVAILABLE
    price: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    size_sqft: int = Field(..., gt=0)
    bedrooms: int = Field(..., ge=0, le=20)
    features: dict[str, Any] = Field(default_factory=dict)
    bathrooms: int = Field(default=1, ge=0, le=20)
    floor_number: int = Field(default=1, ge=0, le=100)


class FlatCreate(FlatBase):
    slug: str = Field(
        ...,
        min_length=3,
        max_length=160,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        description="URL-friendly unique identifier (lowercase letters, numbers, hyphens).",
    )


class FlatUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, min_length=2, max_length=120)
    listing_type: ListingType | None = None
    status: FlatStatus | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    size_sqft: int | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    features: dict[str, Any] | None = None
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    floor_number: int | None = Field(default=None, ge=0, le=100)


class FlatRead(FlatBase):
    id: UUID
    slug: str
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class FlatFilters(BaseModel):
    q: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=120)
    listing_type: ListingType | None = None
    status: FlatStatus | None = None
    is_available: bool | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    min_size_sqft: int | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    parking: bool | None = None
    pet_friendly: bool | None = None
    sort: SortOption = SortOption.NEWEST
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def validate_price_range(self) -> "FlatFilters":
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price cannot be greater than max_price")
        return self


class FlatListResponse(BaseModel):
    items: list[FlatRead]
    total: int
    page: int
    page_size: int
    total_pages: int