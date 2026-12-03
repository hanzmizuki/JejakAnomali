"""Meta routes: health + version."""
from __future__ import annotations

from fastapi import APIRouter

from backend.config import get_settings

VERSION = "1.0.0"

router = APIRouter()


@router.get("/api/v1/health")
async def health():
    s = get_settings()
    return {"status": "ok", "version": VERSION, "llm_enabled": s.llm_enabled}


@router.get("/api/v1/version")
async def version():
    return {"version": VERSION, "api": "v1"}
