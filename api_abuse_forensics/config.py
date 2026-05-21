from __future__ import annotations

from pathlib import Path

PACKAGE_NAME = "api_abuse_forensics"
DEFAULT_DATASET_PATH = Path("dataset/labeled_api_abuse_dataset.csv")
DEFAULT_MODEL_DIR = Path("models")
DEFAULT_REPORT_DIR = Path("reports")

SUPPORTED_LABELS = [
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

NUMERIC_FEATURES = [
    "status_code",
    "response_size",
    "latency_ms",
    "token_age_seconds",
    "sequence_index",
    "delta_time_from_previous",
    "request_rate_per_minute",
]

CATEGORICAL_FEATURES = [
    "http_method",
    "endpoint_template",
    "authorization_present",
    "jwt_present",
    "jwt_valid",
    "jwt_role",
    "jwt_error_reason",
    "is_token_expired",
    "previous_endpoint",
    "next_endpoint",
    "sequence_pattern",
    "object_type",
    "is_cross_user_object_access",
    "expected_role",
    "actual_role",
    "authorization_result",
    "abuse_category",
    "abuse_subcategory",
    "severity",
]

EXCLUDED_TRAINING_COLUMNS = [
    "event_id",
    "request_id",
    "sequence_id",
    "timestamp",
    "actual_client_ip",
    "simulated_source_ip",
    "jwt_raw_hash",
    "jwt_jti",
    "scenario_name",
    "suggested_label",
    "manual_label",
    "label",
    "evidence_reason",
]

SEVERITY_RANK = {
    "informational": 0.1,
    "low": 0.25,
    "medium": 0.55,
    "high": 0.8,
    "critical": 0.95,
}

RECOMMENDED_ACTIONS = {
    "normal": "Continue monitoring.",
    "failed_authentication": "Review failed login attempts and consider temporary account or IP throttling.",
    "expired_token_usage": "Verify token refresh behavior and reject expired credentials.",
    "invalid_token_usage": "Block malformed or invalid token traffic and inspect the client source.",
    "jwt_tampering": "Investigate token integrity failure and rotate affected credentials if needed.",
    "jwt_replay": "Correlate token reuse across IP and User-Agent, then revoke the token if confirmed.",
    "bola_idor": "Inspect object authorization controls and audit cross-user data access.",
    "bfla": "Investigate repeated admin endpoint access from this actor.",
    "rate_limit_abuse": "Apply rate limiting and review burst traffic from the actor.",
    "endpoint_enumeration": "Review object identifier probing and block automated enumeration patterns.",
    "mass_assignment": "Inspect request body handling and enforce server-side allowlists.",
    "privilege_escalation_attempt": "Review authorization checks for privileged operations.",
    "suspicious_request_sequence": "Review the actor timeline for abnormal endpoint transitions.",
    "data_exfiltration_pattern": "Investigate repeated sensitive object access and consider session revocation.",
}
