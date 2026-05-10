from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import init_db
from app.core.scheduler import start_scheduler
from app.services.realtime import refresh_cache
from app.services.user_seed import ensure_default_admin
from app.services.data_seed import seed_data_if_empty

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"]
    ,
    allow_headers=["*"]
)

app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
async def on_startup():
    if settings.auto_create_tables:
        await init_db()
    await ensure_default_admin()
    await seed_data_if_empty()
    await refresh_cache()
    start_scheduler()


@app.get("/health")
async def health_check():
    return {"status": "ok"}
