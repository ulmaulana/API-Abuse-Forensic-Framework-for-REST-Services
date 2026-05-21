from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[4]
DATA_DIR = ROOT_DIR / "web_dashboard" / "backend" / "data"
CASE_STORE = DATA_DIR / "cases.json"
ALLOWED_STATUSES = {"open", "reviewed", "false_positive", "escalated"}
SENSITIVE_KEYS = {"jwt_raw", "raw_jwt", "jwt_token", "authorization", "password", "secret"}


def list_cases() -> list[dict[str, Any]]:
    return _read_cases()


def upsert_case(payload: dict[str, Any]) -> dict[str, Any]:
    cases = _read_cases()
    event = _sanitize(payload.get("event") or {})
    case_id = str(payload.get("case_id") or _case_id(event, payload))
    status = str(payload.get("status") or "open")
    if status not in ALLOWED_STATUSES:
        status = "open"
    now = datetime.now(timezone.utc).isoformat()
    existing = next((item for item in cases if item.get("case_id") == case_id), None)
    case = existing or {
        "case_id": case_id,
        "created_at": now,
    }
    case.update(
        {
            "updated_at": now,
            "status": status,
            "analyst_note": str(payload.get("analyst_note") or ""),
            "event": event,
            "label": payload.get("label") or event.get("predicted_label") or event.get("label"),
            "severity": payload.get("severity") or event.get("predicted_severity") or event.get("severity"),
            "risk_score": payload.get("risk_score") or event.get("risk_score"),
        }
    )
    if existing is None:
        cases.append(case)
    _write_cases(cases)
    return case


def _read_cases() -> list[dict[str, Any]]:
    if not CASE_STORE.exists():
        return []
    try:
        data = json.loads(CASE_STORE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _write_cases(cases: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CASE_STORE.write_text(json.dumps(cases, indent=2, ensure_ascii=False), encoding="utf-8")


def _case_id(event: dict[str, Any], payload: dict[str, Any]) -> str:
    for key in ["request_id", "event_id", "timestamp"]:
        value = event.get(key) or payload.get(key)
        if value:
            return str(value)
    label = event.get("predicted_label") or event.get("label") or "case"
    endpoint = event.get("endpoint_template") or "endpoint"
    return f"{label}:{endpoint}:{len(_read_cases()) + 1}"


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        clean = {}
        for key, child in value.items():
            if key.lower() in SENSITIVE_KEYS:
                continue
            clean[key] = _sanitize(child)
        return clean
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    return value
