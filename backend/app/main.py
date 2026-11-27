from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.router import api
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.repositories.settings_repository import SettingsRepository
from app.services.runtime import RuntimeServices

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO), format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("nci")

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment.lower() != "production":
        Base.metadata.create_all(bind=engine)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    dataset_path = settings.dataset_path
    try:
        with SessionLocal() as db:
            active_path = SettingsRepository(db).get("active_dataset_path")
            if active_path and Path(active_path).exists():
                dataset_path = active_path
        app.state.runtime = RuntimeServices.load(dataset_path)
        logger.info("Loaded %s catalog rows", len(app.state.runtime.dataset.frame))
    except Exception:
        logger.exception("Netflix dataset could not be loaded")
        app.state.runtime = None
    yield

app = FastAPI(title=settings.app_name, version="1.0.0", description="Netflix catalog analytics, recommendations and dataset-grounded AI Analyst API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; object-src 'none'")
    if settings.environment == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled API exception: %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})

app.include_router(api, prefix="/api/v1")

@app.get("/")
def root():
    return {"name": settings.app_name, "version": "1.0.0", "docs": "/docs", "health": "/api/v1/health"}
