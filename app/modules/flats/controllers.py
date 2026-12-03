from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.modules.flats.dependencies import FlatServiceDep
from app.modules.flats.schemas import (
    FlatCreate,
    FlatFilters,
    FlatListResponse,
    FlatRead,
    FlatUpdate,
)
from app.modules.users.dependencies import require_admin

router = APIRouter(prefix="/flats", tags=["flats"])


@router.get("", response_model=FlatListResponse)
async def list_flats(
    filters: Annotated[FlatFilters, Query()], service: FlatServiceDep
) -> FlatListResponse:
    return await service.list_flats(filters)


@router.get("/{slug}", response_model=FlatRead)
async def get_flat(slug: str, service: FlatServiceDep) -> FlatRead:
    return await service.get_flat(slug)


@router.post(
    "",
    response_model=FlatRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_flat(
    data: FlatCreate, service: FlatServiceDep
) -> FlatRead:
    return await service.create_flat(data)


@router.patch(
    "/{slug}",
    response_model=FlatRead,
    dependencies=[Depends(require_admin)],
)
async def update_flat(
    slug: str, data: FlatUpdate, service: FlatServiceDep
) -> FlatRead:
    return await service.update_flat(slug, data)


@router.delete(
    "/{slug}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def archive_flat(slug: str, service: FlatServiceDep) -> None:
    await service.delete_flat(slug)