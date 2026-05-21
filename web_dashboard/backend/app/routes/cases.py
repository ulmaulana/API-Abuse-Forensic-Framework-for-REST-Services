from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.services.case_service import list_cases, upsert_case

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("")
def cases() -> dict[str, object]:
    return {"cases": list_cases()}


@router.post("")
def save_case(payload: dict[str, Any]) -> dict[str, object]:
    return {"case": upsert_case(payload)}
