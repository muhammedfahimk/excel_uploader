from fastapi import FastAPI

from app.api.routes import router as upload_router
from app.config import get_settings
from app.logging_config import configure_logging, get_logger


settings = get_settings()
configure_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "environment": settings.app_env,
    }


app.include_router(upload_router)