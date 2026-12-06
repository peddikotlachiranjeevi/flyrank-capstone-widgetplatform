from fastapi import FastAPI

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.widgets import router as widgets_router
from app.api.routes.public import router as public_router
from app.api.routes.dashboard import router as dashboard_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="A tenant-isolated platform for embeddable lead-capture widgets.",
)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(widgets_router)
app.include_router(public_router)
app.include_router(dashboard_router)