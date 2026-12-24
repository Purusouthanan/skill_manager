"""FastAPI application entry point."""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

import app.models  # noqa: F401  Ensure all ORM models are registered on Base.metadata
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.routers.auth_router import router as auth_router
from app.routers.learner_router import router as learner_router
from app.routers.skill_gap_router import router as skill_gap_router

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(learner_router, prefix=settings.API_V1_PREFIX)
app.include_router(skill_gap_router, prefix=settings.API_V1_PREFIX)


@app.get(f"{settings.API_V1_PREFIX}/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify API and database connectivity."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
