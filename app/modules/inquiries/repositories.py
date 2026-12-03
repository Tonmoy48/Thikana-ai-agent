from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.flats.models import Flat
from app.modules.inquiries.models import Inquiry
from app.modules.inquiries.schemas import InquiryFilters
from app.modules.users.models import User


class InquiryRepository:
    """Database access layer for flat inquiries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def flat_exists(self, flat_id: UUID) -> bool:
        stmt = select(Flat.id).where(Flat.id == flat_id, Flat.is_active.is_(True))
        return (await self.session.scalar(stmt)) is not None

    async def user_exists(self, user_id: UUID) -> bool:
        stmt = select(User.id).where(User.id == user_id, User.is_active.is_(True))
        return (await self.session.scalar(stmt)) is not None

    async def get_by_id(self, inquiry_id: UUID) -> Inquiry | None:
        stmt = select(Inquiry).where(Inquiry.id == inquiry_id)
        return await self.session.scalar(stmt)

    async def search(self, filters: InquiryFilters) -> tuple[list[Inquiry], int]:
        stmt = select(Inquiry)

        if filters.user_id is not None:
            stmt = stmt.where(Inquiry.user_id == filters.user_id)
        if filters.flat_id is not None:
            stmt = stmt.where(Inquiry.flat_id == filters.flat_id)
        if filters.inquiry_type is not None:
            stmt = stmt.where(Inquiry.inquiry_type == filters.inquiry_type)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = await self.session.scalar(count_stmt) or 0

        sort_map = {
            "newest": Inquiry.created_at.desc(),
            "oldest": Inquiry.created_at.asc(),
            "price_asc": Inquiry.offered_price.asc().nulls_last(),
            "price_desc": Inquiry.offered_price.desc().nulls_last(),
        }
        stmt = stmt.order_by(sort_map[filters.sort])

        offset = (filters.page - 1) * filters.page_size
        stmt = stmt.offset(offset).limit(filters.page_size)

        result = await self.session.scalars(stmt)
        return list(result.all()), total

    async def add(self, inquiry: Inquiry) -> Inquiry:
        self.session.add(inquiry)
        await self.session.flush()
        await self.session.refresh(inquiry)
        return inquiry

    async def save(self, inquiry: Inquiry) -> Inquiry:
        await self.session.flush()
        await self.session.refresh(inquiry)
        return inquiry

    async def delete(self, inquiry: Inquiry) -> None:
        await self.session.delete(inquiry)
        await self.session.flush()