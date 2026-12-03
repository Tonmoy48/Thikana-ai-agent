from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.exceptions.errors import ForbiddenError
from app.modules.inquiries.dependencies import InquiryServiceDep
from app.modules.inquiries.schemas import (
    InquiryCreate,
    InquiryFilters,
    InquiryListResponse,
    InquiryRead,
    InquiryUpdate,
)
from app.modules.users.dependencies import CurrentUserDep
from app.modules.users.models import User

router = APIRouter(prefix="/inquiries", tags=["inquiries"])


def _is_admin(user: User) -> bool:
    role = getattr(user.role, "value", user.role)
    return str(role).lower() == "admin"


@router.get("", response_model=InquiryListResponse)
async def list_inquiries(
    filters: Annotated[InquiryFilters, Query()],
    service: InquiryServiceDep,
    current_user: CurrentUserDep,
) -> InquiryListResponse:
    if not _is_admin(current_user):
        filters = filters.model_copy(update={"user_id": current_user.id})
    return await service.list_inquiries(filters)


@router.get("/{inquiry_id}", response_model=InquiryRead)
async def get_inquiry(
    inquiry_id: UUID,
    service: InquiryServiceDep,
    current_user: CurrentUserDep,
) -> InquiryRead:
    inquiry = await service.get_inquiry(inquiry_id)
    if not _is_admin(current_user) and inquiry.user_id != current_user.id:
        raise ForbiddenError("You can only access your own inquiries")
    return inquiry


@router.post("", response_model=InquiryRead, status_code=status.HTTP_201_CREATED)
async def create_inquiry(
    data: InquiryCreate,
    service: InquiryServiceDep,
    current_user: CurrentUserDep,
) -> InquiryRead:
    if not _is_admin(current_user):
        data = data.model_copy(update={"user_id": current_user.id})
    return await service.create_inquiry(data)


@router.patch("/{inquiry_id}", response_model=InquiryRead)
async def update_inquiry(
    inquiry_id: UUID,
    data: InquiryUpdate,
    service: InquiryServiceDep,
    current_user: CurrentUserDep,
) -> InquiryRead:
    inquiry = await service.get_inquiry(inquiry_id)
    if not _is_admin(current_user) and inquiry.user_id != current_user.id:
        raise ForbiddenError("You can only modify your own inquiries")
    return await service.update_inquiry(inquiry_id, data)


@router.delete("/{inquiry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inquiry(
    inquiry_id: UUID,
    service: InquiryServiceDep,
    current_user: CurrentUserDep,
) -> None:
    inquiry = await service.get_inquiry(inquiry_id)
    if not _is_admin(current_user) and inquiry.user_id != current_user.id:
        raise ForbiddenError("You can only delete your own inquiries")
    await service.delete_inquiry(inquiry_id)