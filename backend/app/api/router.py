from fastapi import APIRouter

from app.api.assets import router as assets_router
from app.api.memory import router as memory_router
from app.api.guardian import router as guardian_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(assets_router)
api_router.include_router(memory_router)
api_router.include_router(guardian_router)
