from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


SCENARIOS = [
    "normal",
    "failed_authentication",
    "expired_token_usage",
    "invalid_token_usage",
    "jwt_tampering",
    "jwt_replay",
    "bola_idor",
    "bfla",
    "rate_limit_abuse",
    "endpoint_enumeration",
    "mass_assignment",
    "privilege_escalation_attempt",
    "suspicious_request_sequence",
    "data_exfiltration_pattern",
]


def _base_event() -> dict[str, Any]:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    ts = now.isoformat().replace("+00:00", "Z")
    iat = int(now.timestamp()) - 300
    exp = int(now.timestamp()) + 3300
    return {
        "timestamp": ts,
        "source_ip": "198.51.100.20",
        "user_agent": "Mozilla/5.0 API Abuse Dashboard",
        "http_method": "GET",
        "endpoint": "/api/profile",
        "endpoint_template": "/api/profile",
        "status_code": 200,
        "response_size": 512,
        "latency_ms": 32.4,
        "jwt_present": True,
        "jwt_valid": True,
        "jwt_error_reason": "",
        "jwt_claims": {
            "sub": "user_001",
            "role": "customer",
            "scope": "read:profile read:orders",
            "jti": "token-normal-001",
            "iat": iat,
            "exp": exp,
            "iss": "api-abuse-lab",
            "aud": "api-abuse-dataset",
        },
        "object_id_accessed": "",
        "object_owner_id": "",
        "object_type": "profile",
        "expected_role": "customer",
        "actual_role": "customer",
        "authorization_result": "allowed",
        "is_cross_user_object_access": False,
        "sequence_index": 1,
        "previous_endpoint": "missing",
        "next_endpoint": "missing",
        "delta_time_from_previous": 0.0,
        "request_rate_per_minute": 8.0,
        "sequence_pattern": "/api/profile",
        "abuse_category": "normal",
        "abuse_subcategory": "baseline",
        "severity": "informational",
    }


def scenario_event(name: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    scenario = name if name in SCENARIOS else "normal"
    event = _base_event()

    if scenario == "failed_authentication":
        event.update(
            {
                "http_method": "POST",
                "endpoint": "/api/auth/login",
                "endpoint_template": "/api/auth/login",
                "status_code": 401,
                "jwt_present": False,
                "jwt_valid": False,
                "jwt_error_reason": "missing_token",
                "jwt_claims": {},
                "expected_role": "public",
                "actual_role": "missing",
                "authorization_result": "denied",
                "severity": "low",
            }
        )
    elif scenario == "expired_token_usage":
        event["jwt_valid"] = False
        event["jwt_error_reason"] = "token_expired"
        event["is_token_expired"] = True
        event["jwt_claims"]["exp"] = event["jwt_claims"]["iat"] - 30
        event["status_code"] = 401
        event["authorization_result"] = "denied"
        event["severity"] = "low"
    elif scenario == "invalid_token_usage":
        event["jwt_valid"] = False
        event["jwt_error_reason"] = "malformed_token"
        event["status_code"] = 401
        event["authorization_result"] = "denied"
        event["severity"] = "low"
    elif scenario == "jwt_tampering":
        event["endpoint"] = "/api/admin/users"
        event["endpoint_template"] = "/api/admin/users"
        event["jwt_valid"] = False
        event["jwt_error_reason"] = "signature_invalid"
        event["jwt_claims"]["role"] = "admin"
        event["actual_role"] = "admin"
        event["expected_role"] = "admin"
        event["status_code"] = 401
        event["authorization_result"] = "denied"
        event["severity"] = "high"
    elif scenario == "jwt_replay":
        event["jwt_claims"]["jti"] = "token-replayed-777"
        event["source_ip"] = "203.0.113.55"
        event["user_agent"] = "curl/8.1 replay-client"
        event["request_rate_per_minute"] = 145.0
        event["jwt_replay_detected"] = True
        event["jwt_replay_previous_source_ip"] = "198.51.100.20"
        event["jwt_replay_previous_user_agent"] = "Mozilla/5.0 API Abuse Dashboard"
        event["abuse_category"] = "jwt"
        event["abuse_subcategory"] = "token_replay_context_change"
        event["severity"] = "high"
    elif scenario == "bola_idor":
        event["endpoint"] = "/api/orders/order_2001"
        event["endpoint_template"] = "/api/orders/{order_id}"
        event["object_id_accessed"] = "order_2001"
        event["object_owner_id"] = "user_002"
        event["object_type"] = "order"
        event["is_cross_user_object_access"] = True
        event["sequence_pattern"] = "/api/profile -> /api/orders/{order_id}"
        event["severity"] = "high"
    elif scenario == "bfla":
        event["endpoint"] = "/api/admin/users"
        event["endpoint_template"] = "/api/admin/users"
        event["status_code"] = 403
        event["expected_role"] = "admin"
        event["actual_role"] = "customer"
        event["jwt_claims"]["role"] = "customer"
        event["authorization_result"] = "denied"
        event["severity"] = "high"
    elif scenario == "rate_limit_abuse":
        event["request_rate_per_minute"] = 360.0
        event["delta_time_from_previous"] = 0.25
        event["sequence_index"] = 48
        event["previous_endpoint"] = "/api/profile"
        event["next_endpoint"] = "/api/profile"
        event["sequence_pattern"] = "repeat:/api/profile x48"
        event["severity"] = "medium"
    elif scenario == "endpoint_enumeration":
        event["endpoint"] = "/api/orders/order_1090"
        event["endpoint_template"] = "/api/orders/{order_id}"
        event["status_code"] = 404
        event["sequence_index"] = 29
        event["request_rate_per_minute"] = 180.0
        event["sequence_pattern"] = "/api/orders/order_1088 -> /api/orders/order_1089 -> /api/orders/order_1090"
        event["severity"] = "medium"
    elif scenario == "mass_assignment":
        event["http_method"] = "PUT"
        event["endpoint"] = "/api/profile"
        event["endpoint_template"] = "/api/profile"
        event["status_code"] = 403
        event["abuse_category"] = "authorization"
        event["abuse_subcategory"] = "mass_assignment_role_field"
        event["authorization_result"] = "denied"
        event["severity"] = "medium"
    elif scenario == "privilege_escalation_attempt":
        event["http_method"] = "DELETE"
        event["endpoint"] = "/api/admin/users/user_002"
        event["endpoint_template"] = "/api/admin/users/{user_id}"
        event["status_code"] = 403
        event["expected_role"] = "admin"
        event["actual_role"] = "customer"
        event["authorization_result"] = "denied"
        event["severity"] = "high"
    elif scenario == "suspicious_request_sequence":
        event["sequence_index"] = 8
        event["request_rate_per_minute"] = 155.0
        event["previous_endpoint"] = "/api/invoices/{invoice_id}"
        event["endpoint"] = "/api/admin/users"
        event["endpoint_template"] = "/api/admin/users"
        event["next_endpoint"] = "/api/orders/{order_id}"
        event["status_code"] = 403
        event["expected_role"] = "admin"
        event["actual_role"] = "customer"
        event["authorization_result"] = "denied"
        event["sequence_pattern"] = "/api/profile -> /api/invoices/{invoice_id} -> /api/admin/users -> /api/orders/{order_id}"
        event["severity"] = "medium"
    elif scenario == "data_exfiltration_pattern":
        event["endpoint"] = "/api/invoices/invoice_1008"
        event["endpoint_template"] = "/api/invoices/{invoice_id}"
        event["object_id_accessed"] = "invoice_1008"
        event["object_owner_id"] = "user_002"
        event["object_type"] = "invoice"
        event["is_cross_user_object_access"] = True
        event["sequence_index"] = 64
        event["request_rate_per_minute"] = 420.0
        event["previous_endpoint"] = "/api/invoices/{invoice_id}"
        event["next_endpoint"] = "/api/invoices/{invoice_id}"
        event["sequence_pattern"] = "/api/invoices/{invoice_id} -> /api/invoices/{invoice_id} -> /api/invoices/{invoice_id} -> /api/invoices/{invoice_id} -> /api/invoices/{invoice_id}"
        event["severity"] = "high"

    if scenario not in {"normal", "failed_authentication", "jwt_replay"} and event.get("jwt_claims"):
        event["jwt_claims"]["jti"] = f"token-{scenario}-001"

    event["scenario"] = scenario
    if overrides:
        event = _deep_merge(event, overrides)
    return event


def _deep_merge(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged
