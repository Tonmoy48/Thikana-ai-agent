import math

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.flats.models import Flat
from app.modules.flats.repositories import FlatRepository
from app.modules.flats.schemas import (
    FlatCreate,
    FlatFilters,
    FlatListResponse,
    FlatRead,
    FlatUpdate,
)


class FlatService:
    """Business logic for managing and searching flats."""

    def __init__(self, repo: FlatRepository) -> None:
        self.repo = repo

    async def list_flats(self, filters: FlatFilters) -> FlatListResponse:
        items, total = await self.repo.search(filters)
        total_pages = math.ceil(total / filters.page_size) if total > 0 else 0
        return FlatListResponse(
            items=[FlatRead.model_validate(flat) for flat in items],
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=total_pages,
        )

    async def get_flat(self, slug: str) -> FlatRead:
        flat = await self.repo.get_by_slug(slug)
        if flat is None:
            raise NotFoundError("Flat", slug)
        return FlatRead.model_validate(flat)

    async def create_flat(self, payload: FlatCreate) -> FlatRead:
        if await self.repo.exists_by_slug(payload.slug):
            raise ConflictError("Flat", payload.slug)

        flat = Flat(**payload.model_dump())
        created = await self.repo.add(flat)
        return FlatRead.model_validate(created)

    async def update_flat(self, slug: str, payload: FlatUpdate) -> FlatRead:
        flat = await self.repo.get_by_slug(slug)
        if flat is None:
            raise NotFoundError("Flat", slug)

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(flat, field, value)

        updated = await self.repo.save(flat)
        return FlatRead.model_validate(updated)

    async def delete_flat(self, slug: str) -> None:
        flat = await self.repo.get_by_slug(slug)
        if flat is None:
            raise NotFoundError("Flat", slug)

        flat.is_active = False
        await self.repo.save(flat)