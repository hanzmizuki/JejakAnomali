"""App factory: FastAPI app with security middleware, versioned API routes,
and static frontend mount. OpenAPI docs can be disabled for production."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import routes_check, routes_feedback, routes_logs, routes_meta, routes_qr
from backend.config import get_settings
from backend.security import (
    FRIENDLY_ERROR,
    SecurityHeadersMiddleware,
    SizeLimitMiddleware,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MAX_BODY_BYTES = 6 * 1024 * 1024  # covers 5 MB log + multipart overhead


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="JejakAnomali",
        description="Scam message triage + log anomaly detection. Rules-first, explainable, offline.",
        version=routes_meta.VERSION,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    app.add_middleware(
        SizeLimitMiddleware,
        max_body_bytes=MAX_BODY_BYTES,
        friendly=FRIENDLY_ERROR,
    )
    app.add_middleware(SecurityHeadersMiddleware)

    app.include_router(routes_meta.router)
    app.include_router(routes_check.router)
    app.include_router(routes_logs.router)
    app.include_router(routes_qr.router)
    app.include_router(routes_feedback.router)

    # static frontend at /
    if FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app


app = create_app()
