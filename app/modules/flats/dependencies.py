from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.flats.repositories import FlatRepository
from app.modules.flats.services import FlatService


def get_flat_repository(session: SessionDep) -> FlatRepository:
    return FlatRepository(session)


FlatRepositoryDep = Annotated[FlatRepository, Depends(get_flat_repository)]


def get_flat_service(repo: FlatRepositoryDep) -> FlatService:
    return FlatService(repo)


FlatServiceDep = Annotated[FlatService, Depends(get_flat_service)]