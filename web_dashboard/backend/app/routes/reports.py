from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.services.report_service import list_reports, read_report
from app.services.report_service import REPORT_DIR

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("")
def reports() -> dict[str, object]:
    return {"reports": list_reports()}


@router.get("/{report_name}")
def report(report_name: str) -> dict[str, object]:
    try:
        return read_report(report_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Report not found") from exc


@router.get("/assets/{report_name}")
def report_asset(report_name: str) -> FileResponse:
    safe_name = Path(report_name).name
    path = REPORT_DIR / safe_name
    if not path.exists() or path.suffix.lower() != ".png":
        raise HTTPException(status_code=404, detail="Report asset not found")
    return FileResponse(path)
