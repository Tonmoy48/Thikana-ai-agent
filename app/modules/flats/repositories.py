from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import or_

from app.modules.flats.models import Flat
from app.modules.flats.schemas import FlatFilters, SortOption

SORTS = {
    SortOption.NEWEST: Flat.created_at.desc(),
    SortOption.PRICE_ASC: Flat.price.asc(),
    SortOption.PRICE_DESC: Flat.price.desc(),
    SortOption.SIZE_DESC: Flat.size_sqft.desc(),
    SortOption.TITLE: Flat.title.asc(),
}


class FlatRepository:
    """All SQL for flats lives here."""

    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def add(self, flat: Flat) -> Flat:
        self.db_session.add(flat)
        return await self.save(flat)

    async def save(self, flat: Flat) -> Flat:
        await self.db_session.flush()
        await self.db_session.refresh(flat)
        return flat

    async def get_by_slug(self, slug: str) -> Flat | None:
        stmt = select(Flat).where(Flat.slug == slug, Flat.is_active.is_(True))
        return await self.db_session.scalar(stmt)

    async def exists_by_slug(self, slug: str) -> bool:
        stmt = select(Flat.id).where(Flat.slug == slug, Flat.is_active.is_(True))
        return await self.db_session.scalar(stmt) is not None

    def _filtered(self, f: FlatFilters) -> Select:
        stmt = select(Flat).where(Flat.is_active.is_(True))

        if f.q:
            pattern = f"%{f.q}%"
            stmt = stmt.where(
                or_(
                    Flat.title.ilike(pattern),
                    Flat.description.ilike(pattern),
                    Flat.location.ilike(pattern),
                )
            )
        if f.location:
            stmt = stmt.where(Flat.location.ilike(f"%{f.location}%"))
        if f.listing_type:
            stmt = stmt.where(Flat.listing_type == f.listing_type)
        if f.status:
            stmt = stmt.where(Flat.status == f.status)
        if f.is_available is True:
            stmt = stmt.where(Flat.status == "available")
        elif f.is_available is False:
            stmt = stmt.where(Flat.status != "available")
        if f.min_price is not None:
            stmt = stmt.where(Flat.price >= f.min_price)
        if f.max_price is not None:
            stmt = stmt.where(Flat.price <= f.max_price)
        if f.min_size_sqft is not None:
            stmt = stmt.where(Flat.size_sqft >= f.min_size_sqft)
        if f.bedrooms is not None:
            stmt = stmt.where(Flat.bedrooms == f.bedrooms)
        if f.parking is not None:
            stmt = stmt.where(Flat.features["parking"].as_boolean().is_(f.parking))
        if f.pet_friendly is not None:
            stmt = stmt.where(
                Flat.features["pet_friendly"].as_boolean().is_(f.pet_friendly)
            )

        return stmt

    async def search(self, f: FlatFilters) -> tuple[list[Flat], int]:
        base = self._filtered(f)
        total = await self.db_session.scalar(
            select(func.count()).select_from(base.subquery())
        )
        stmt = (
            base.order_by(SORTS[f.sort], Flat.id)
            .offset((f.page - 1) * f.page_size)
            .limit(f.page_size)
        )
        items = (await self.db_session.scalars(stmt)).all()
        return list(items), total or 0