from fastapi import APIRouter

from app.api.v1 import admin, auth, visitor

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(visitor.router, prefix="/visitor", tags=["visitor"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
