from fastapi.routing import APIRouter

from app.modules.chat.controllers import router as chat_router
from app.modules.flats.controllers import router as flats_router
from app.modules.inquiries.controllers import router as inquiries_router
from app.modules.knowledge.controllers import router as knowledge_router
from app.modules.users.controllers import router as auth_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(flats_router)
api_router.include_router(inquiries_router)
api_router.include_router(auth_router)
api_router.include_router(chat_router)
api_router.include_router(knowledge_router)