import math
from uuid import UUID

from app.core.exceptions.errors import NotFoundError
from app.modules.inquiries.models import Inquiry
from app.modules.inquiries.repositories import InquiryRepository
from app.modules.inquiries.schemas import (
    InquiryCreate,
    InquiryFilters,
    InquiryListResponse,
    InquiryRead,
    InquiryUpdate,
)


class InquiryService:
    """Business logic for creating and managing flat inquiries."""

    def __init__(self, repo: InquiryRepository) -> None:
        self.repo = repo

    async def list_inquiries(self, filters: InquiryFilters) -> InquiryListResponse:
        items, total = await self.repo.search(filters)
        total_pages = math.ceil(total / filters.page_size) if total > 0 else 0
        return InquiryListResponse(
            items=[InquiryRead.model_validate(item) for item in items],
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=total_pages,
        )

    async def get_inquiry(self, inquiry_id: UUID) -> InquiryRead:
        inquiry = await self.repo.get_by_id(inquiry_id)
        if inquiry is None:
            raise NotFoundError("Inquiry", str(inquiry_id))
        return InquiryRead.model_validate(inquiry)

    async def create_inquiry(self, payload: InquiryCreate) -> InquiryRead:
        if not await self.repo.user_exists(payload.user_id):
            raise NotFoundError("User", str(payload.user_id))
        if not await self.repo.flat_exists(payload.flat_id):
            raise NotFoundError("Flat", str(payload.flat_id))

        inquiry = Inquiry(**payload.model_dump())
        created = await self.repo.add(inquiry)
        return InquiryRead.model_validate(created)

    async def update_inquiry(
        self, inquiry_id: UUID, payload: InquiryUpdate
    ) -> InquiryRead:
        inquiry = await self.repo.get_by_id(inquiry_id)
        if inquiry is None:
            raise NotFoundError("Inquiry", str(inquiry_id))

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(inquiry, field, value)

        updated = await self.repo.save(inquiry)
        return InquiryRead.model_validate(updated)

    async def delete_inquiry(self, inquiry_id: UUID) -> None:
        inquiry = await self.repo.get_by_id(inquiry_id)
        if inquiry is None:
            raise NotFoundError("Inquiry", str(inquiry_id))

        await self.repo.delete(inquiry)