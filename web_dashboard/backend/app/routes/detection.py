from __future__ import annotations

from fastapi import APIRouter

from app.schemas import BatchDetectRequest, DetectEventRequest
from app.services.detector_service import analyze_event, analyze_rows

router = APIRouter(prefix="/api/detect", tags=["detection"])


@router.post("/event")
def detect_event(payload: DetectEventRequest) -> dict[str, object]:
    return {"result": analyze_event(payload.event)}


@router.post("/batch")
def detect_batch(payload: BatchDetectRequest) -> dict[str, object]:
    rows = analyze_rows(payload.rows, payload.limit)
    return {"rows": rows, "count": len(rows)}

