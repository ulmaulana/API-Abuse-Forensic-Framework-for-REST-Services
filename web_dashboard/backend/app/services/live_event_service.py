from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[4]
DATA_DIR = ROOT_DIR / "web_dashboard" / "backend" / "data"
LIVE_STORE = DATA_DIR / "live_events.json"
SENSITIVE_KEYS = {"jwt_raw", "raw_jwt", "jwt_token", "authorization", "password", "secret"}


def list_live_events() -> list[dict[str, Any]]:
    return _read_live_events()


def save_live_event(scenario: str, event: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    record = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "scenario": scenario,
        "event": _sanitize(event),
        "result": _sanitize(result),
    }
    _write_live_events([record])
    return record


def clear_live_events() -> None:
    _write_live_events([])


def live_event_rows() -> list[dict[str, Any]]:
    rows = []
    for record in _read_live_events():
        event = record.get("event") or {}
        result = record.get("result") or {}
        jwt_claims = event.get("jwt_claims") or {}
        row = {
            **event,
            "scenario": record.get("scenario"),
            "saved_at": record.get("saved_at"),
            "timestamp": event.get("timestamp") or record.get("saved_at"),
            "source_ip": event.get("source_ip") or event.get("simulated_source_ip") or event.get("actual_client_ip"),
            "simulated_source_ip": event.get("simulated_source_ip") or event.get("source_ip"),
            "jwt_sub": event.get("jwt_sub") or jwt_claims.get("sub"),
            "jwt_role": event.get("jwt_role") or event.get("actual_role") or jwt_claims.get("role"),
            "jwt_jti": event.get("jwt_jti") or jwt_claims.get("jti"),
            "jwt_valid": event.get("jwt_valid"),
            "predicted_label": result.get("label"),
            "label": result.get("label"),
            "predicted_severity": result.get("severity"),
            "severity": result.get("severity"),
            "risk_score": result.get("risk_score"),
            "model_confidence": result.get("model_confidence"),
            "is_abuse": result.get("is_abuse"),
            "evidence": result.get("evidence"),
            "predicted_recommended_action": result.get("recommended_action"),
        }
        rows.append(row)
    return rows


def _read_live_events() -> list[dict[str, Any]]:
    if not LIVE_STORE.exists():
        return []
    try:
        data = json.loads(LIVE_STORE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _write_live_events(events: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LIVE_STORE.write_text(json.dumps(events[:1], indent=2, ensure_ascii=False), encoding="utf-8")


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
