from typing import Annotated

from app.modules.knowledge.dependencies import KnowledgeServiceDep
from fastapi import Depends

from app.integrations.llm.dependencies import LLMDep
from app.modules.chat.services import ChatService
from app.modules.flats.dependencies import FlatServiceDep


def get_chat_service(
    llm: LLMDep,
    products: FlatServiceDep,
    knowledge: KnowledgeServiceDep,
) -> ChatService:
    return ChatService(llm, products, knowledge)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]