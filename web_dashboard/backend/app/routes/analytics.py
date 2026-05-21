from __future__ import annotations

from fastapi import APIRouter

from app.services.analytics_service import (
    load_correlation_graph,
    load_dashboard_analytics,
    load_full_analytics,
    load_timeline,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/full")
def full() -> dict[str, object]:
    return load_full_analytics()


@router.get("/dashboard")
def dashboard() -> dict[str, object]:
    return load_dashboard_analytics()


@router.get("/correlation")
def correlation() -> dict[str, object]:
    return load_correlation_graph()


@router.get("/timeline")
def timeline() -> dict[str, object]:
    return load_timeline()
