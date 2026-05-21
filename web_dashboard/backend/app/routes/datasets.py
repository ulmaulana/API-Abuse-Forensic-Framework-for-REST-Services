from __future__ import annotations

from fastapi import APIRouter

from app.services.dataset_service import load_summary

router = APIRouter(tags=["datasets"])


@router.get("/api/summary")
def summary() -> dict[str, object]:
    return load_summary()

