from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import admin, auth, books, recommendations
from app.application.services import seed_admin
from app.domain.models import Base
from app.infrastructure.config import BACKEND_DIR, get_settings
from app.infrastructure.database import SessionLocal, engine
from app.infrastructure.recommender_adapter import DatabaseRecommender

logging.basicConfig(level=logging.INFO, format='{"level":"%(levelname)s","message":"%(message)s"}')
logger = logging.getLogger("card-catalog")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_logging(request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("unhandled_error", extra={"request_id": request_id})
            return JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": request_id})
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        response.headers["x-request-id"] = request_id
        logger.info(
            "request",
            extra={"request_id": request_id, "path": request.url.path, "status": response.status_code, "ms": elapsed},
        )
        return response

    app.include_router(auth.router, prefix=settings.api_prefix)
    app.include_router(books.router, prefix=settings.api_prefix)
    app.include_router(recommendations.router, prefix=settings.api_prefix)
    app.include_router(admin.router, prefix=settings.api_prefix)
    upload_dir = BACKEND_DIR / settings.upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=upload_dir), name="uploads")

    @app.on_event("startup")
    def startup():
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_admin(db)
        app.state.recommender = DatabaseRecommender(SessionLocal)

    return app


app = create_app()
