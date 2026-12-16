"""AGROCLIMATE INTELLIGENCE backend application entrypoint."""
import logging
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import settings
from app.db.session import Base, engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("agroclimate")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Climate-Adaptive Crop Planning and Sowing Advisory Platform (Tamil Nadu).",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": exc.errors()[:10]})


@app.middleware("http")
async def catch_all_errors(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:  # pragma: no cover - defensive safety net
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.on_event("startup")
def on_startup() -> None:
    # Bootstrap path: SQLite dev/test databases get schema + seed automatically.
    # PostgreSQL deployments apply schema through Alembic migrations instead.
    if settings.DATABASE_URL.startswith("sqlite"):
        from app.db.init_db import init_database
        admin_email = os.getenv("ADMIN_EMAIL")
        admin_password = os.getenv("ADMIN_PASSWORD")
        result = init_database(admin_email, admin_password)
        logger.info("Bootstrap init: %s", {k: v for k, v in result.items() if k != "seeded_at"})
    else:
        # Ensure seed reference data exists on migrated PostgreSQL databases.
        from app.db.session import SessionLocal
        from app.seed.seed import run_seed
        db = SessionLocal()
        try:
            run_seed(db, os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD"))
        finally:
            db.close()
    try:
        from app.db.session import SessionLocal
        from app.services.ml_service import sync_model_versions
        db = SessionLocal()
        try:
            sync_model_versions(db)
        finally:
            db.close()
    except Exception:
        logger.info("ML artifacts not registered yet (train with ml/train.py)")


@app.get("/healthz", include_in_schema=False)
def liveness():
    return {"status": "alive"}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
