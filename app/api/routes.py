from fastapi import APIRouter
from app.endpoints_auth import router as auth_router
from app.endp_ai import router as ai_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(ai_router)
