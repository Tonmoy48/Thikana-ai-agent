from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.inquiries.repositories import InquiryRepository
from app.modules.inquiries.services import InquiryService


def get_inquiry_repository(session: SessionDep) -> InquiryRepository:
    return InquiryRepository(session)


InquiryRepositoryDep = Annotated[InquiryRepository, Depends(get_inquiry_repository)]


def get_inquiry_service(repo: InquiryRepositoryDep) -> InquiryService:
    return InquiryService(repo)


InquiryServiceDep = Annotated[InquiryService, Depends(get_inquiry_service)]