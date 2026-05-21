from __future__ import annotations

from typing import Any

from api_abuse_forensics.feature_builder import parse_bool


def jwt_evidence(row: dict[str, Any]) -> list[str]:
    evidence: list[str] = []
    jwt_present = parse_bool(row.get("jwt_present"))
    jwt_valid = parse_bool(row.get("jwt_valid"))
    expired = parse_bool(row.get("is_token_expired"))
    reason = row.get("jwt_error_reason")

    if jwt_present and jwt_valid is False:
        detail = f"JWT was present but invalid"
        if reason and str(reason) not in {"missing", "nan", "None"}:
            detail += f" because {reason}"
        evidence.append(detail + ".")
    if expired:
        evidence.append("JWT expiration claim indicates the token was expired at request time.")
    return evidence
