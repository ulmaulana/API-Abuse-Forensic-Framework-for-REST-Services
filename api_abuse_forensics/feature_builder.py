from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd


def parse_bool(value: Any) -> bool | None:
    if value is None or value is pd.NA:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n", "", "nan", "none"}:
        return False
    return None


def parse_timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def normalize_event(event: dict[str, Any]) -> dict[str, Any]:
    jwt_claims = event.get("jwt_claims") or {}
    timestamp = parse_timestamp(event.get("timestamp"))
    now_ts = timestamp.timestamp() if timestamp else None
    jwt_iat = jwt_claims.get("iat", event.get("jwt_iat"))
    jwt_exp = jwt_claims.get("exp", event.get("jwt_exp"))

    token_age = event.get("token_age_seconds")
    if token_age is None and now_ts is not None and jwt_iat:
        token_age = max(0.0, now_ts - float(jwt_iat))

    expired = event.get("is_token_expired")
    if expired is None and now_ts is not None and jwt_exp:
        expired = now_ts > float(jwt_exp)

    status_code = int(event.get("status_code", 0) or 0)
    jwt_present = event.get("jwt_present")
    if jwt_present is None:
        jwt_present = bool(jwt_claims)
    jwt_valid = event.get("jwt_valid")
    if jwt_valid is None:
        jwt_valid = bool(jwt_claims) and not bool(event.get("jwt_error_reason")) and not bool(expired)

    endpoint_template = event.get("endpoint_template") or event.get("endpoint") or "missing"
    actual_role = event.get("actual_role") or jwt_claims.get("role") or event.get("jwt_role") or "missing"
    authorization_result = event.get("authorization_result")
    if not authorization_result:
        authorization_result = "denied" if status_code in {401, 403} else "allowed"

    return {
        **event,
        "timestamp": event.get("timestamp"),
        "source_ip": event.get("source_ip") or event.get("simulated_source_ip") or event.get("actual_client_ip"),
        "simulated_source_ip": event.get("simulated_source_ip") or event.get("source_ip"),
        "http_method": event.get("http_method", "GET"),
        "endpoint_template": endpoint_template,
        "status_code": status_code,
        "response_size": event.get("response_size", 0),
        "latency_ms": event.get("latency_ms", 0.0),
        "authorization_present": event.get("authorization_present", jwt_present),
        "jwt_present": jwt_present,
        "jwt_valid": jwt_valid,
        "jwt_sub": event.get("jwt_sub") or jwt_claims.get("sub"),
        "jwt_role": actual_role,
        "jwt_scope": event.get("jwt_scope") or jwt_claims.get("scope"),
        "jwt_iat": jwt_iat,
        "jwt_exp": jwt_exp,
        "jwt_jti": event.get("jwt_jti") or jwt_claims.get("jti"),
        "jwt_iss": event.get("jwt_iss") or jwt_claims.get("iss"),
        "jwt_aud": event.get("jwt_aud") or jwt_claims.get("aud"),
        "token_age_seconds": token_age if token_age is not None else 0.0,
        "is_token_expired": expired if expired is not None else False,
        "jwt_error_reason": event.get("jwt_error_reason") or "missing",
        "sequence_index": event.get("sequence_index", 1),
        "previous_endpoint": event.get("previous_endpoint") or "missing",
        "next_endpoint": event.get("next_endpoint") or "missing",
        "delta_time_from_previous": event.get("delta_time_from_previous", 0.0),
        "request_rate_per_minute": event.get("request_rate_per_minute", 0.0),
        "sequence_pattern": event.get("sequence_pattern") or str(endpoint_template),
        "object_type": event.get("object_type") or "missing",
        "is_cross_user_object_access": event.get("is_cross_user_object_access", False),
        "expected_role": event.get("expected_role") or "public",
        "actual_role": actual_role,
        "authorization_result": authorization_result,
        "abuse_category": event.get("abuse_category") or "unknown",
        "abuse_subcategory": event.get("abuse_subcategory") or "unknown",
        "severity": event.get("severity") or "informational",
        "object_id_accessed": event.get("object_id_accessed") or "",
        "object_owner_id": event.get("object_owner_id") or "",
        "user_agent": event.get("user_agent") or "missing",
    }


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    if "source_ip" not in normalized.columns:
        if "simulated_source_ip" in normalized.columns:
            normalized["source_ip"] = normalized["simulated_source_ip"]
        elif "actual_client_ip" in normalized.columns:
            normalized["source_ip"] = normalized["actual_client_ip"]
    if "actual_role" not in normalized.columns and "jwt_role" in normalized.columns:
        normalized["actual_role"] = normalized["jwt_role"]
    if "endpoint_template" not in normalized.columns and "endpoint" in normalized.columns:
        normalized["endpoint_template"] = normalized["endpoint"]
    return normalized
