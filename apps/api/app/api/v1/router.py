from fastapi import APIRouter

from app.api.v1.auth import me_router
from app.api.v1.auth import router as auth_router
from app.api.v1.locations import router as locations_router

# Endpoint groups (properties, seller, admin, ...) are added here task by task.
router = APIRouter()
router.include_router(auth_router)
router.include_router(me_router)
router.include_router(locations_router)
