from fastapi import APIRouter

from app.api.v1.auth import me_router
from app.api.v1.auth import router as auth_router

# Endpoint groups (locations, properties, ...) are added here task by task.
router = APIRouter()
router.include_router(auth_router)
router.include_router(me_router)
