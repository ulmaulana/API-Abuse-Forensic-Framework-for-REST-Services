from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from api_abuse_forensics.config import RECOMMENDED_ACTIONS, SEVERITY_RANK
from api_abuse_forensics.feature_builder import normalize_dataframe, normalize_event, parse_bool
from api_abuse_forensics.jwt_analyzer import jwt_evidence
from api_abuse_forensics.preprocessing import prepare_model_input
from api_abuse_forensics.sequence_analyzer import SequenceAnalyzer
from api_abuse_forensics.types import DetectionResult


class AbuseDetector:
    def __init__(self, model_path: str | Path = "models/multiclass_classifier.pkl") -> None:
        self.model_path = Path(model_path)
        self.bundle: dict[str, Any] = {}
        self.model: Any | None = None
        self.last_correlated_event: dict[str, Any] | None = None
        self.sequence_analyzer = SequenceAnalyzer()
        if self.model_path.exists():
            self.load_model(self.model_path)

    def load_model(self, path: str | Path) -> "AbuseDetector":
        loaded = joblib.load(path)
        self.bundle = loaded if isinstance(loaded, dict) else {"model": loaded, "task": "multiclass"}
        self.model = self.bundle["model"]
        return self

    @property
    def numeric_features(self) -> list[str]:
        return list(self.bundle.get("numeric_features", []))

    @property
    def categorical_features(self) -> list[str]:
        return list(self.bundle.get("categorical_features", []))

    def analyze_event(self, event: dict[str, Any]) -> DetectionResult:
        if self.model is None:
            self.load_model(self.model_path)
        row = self.sequence_analyzer.correlate_event(normalize_event(event))
        self.last_correlated_event = row
        result_df = self._predict_dataframe(pd.DataFrame([row]))
        return self._row_to_result({**row, **result_df.iloc[0].to_dict()})

    def analyze_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.model is None:
            self.load_model(self.model_path)
        prediction_df = self._predict_dataframe(normalize_dataframe(df))
        results = []
        for idx, pred_row in prediction_df.iterrows():
            source = df.iloc[idx].to_dict() if idx in df.index else {}
            result = self._row_to_result({**source, **pred_row.to_dict()})
            payload = result.to_dict()
            payload["predicted_label"] = payload.pop("label")
            payload["predicted_severity"] = payload.pop("severity")
            payload["predicted_recommended_action"] = payload.pop("recommended_action")
            if "label" not in df.columns:
                payload["label"] = payload["predicted_label"]
            if "severity" not in df.columns:
                payload["severity"] = payload["predicted_severity"]
            results.append(payload)
        return pd.concat([df.reset_index(drop=True), pd.DataFrame(results)], axis=1)

    def _predict_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        numeric = self.numeric_features
        categorical = self.categorical_features
        X = prepare_model_input(df, numeric, categorical)
        labels = self.model.predict(X)
        confidences = []
        if hasattr(self.model, "predict_proba"):
            probabilities = self.model.predict_proba(X)
            classes = list(self.model.classes_)
            for label, probs in zip(labels, probabilities):
                label_idx = classes.index(label)
                confidences.append(float(probs[label_idx]))
        else:
            confidences = [1.0] * len(labels)
        return pd.DataFrame({"predicted_label": labels, "model_confidence": confidences}, index=df.index)

    def _row_to_result(self, row: dict[str, Any]) -> DetectionResult:
        predicted_label = str(row.get("predicted_label") or row.get("label") or "normal")
        inferred_label = self._infer_label_from_rules(row)
        label = inferred_label if inferred_label != "normal" else predicted_label
        evidence = self.generate_evidence({**row, "label": label})
        severity = self._severity(row, label, evidence)
        confidence = float(row.get("model_confidence") or 0.0)
        risk_score = self._risk_score(label, severity, confidence, evidence)
        is_abuse = label != "normal" or bool(evidence and severity in {"medium", "high", "critical"})
        return DetectionResult(
            is_abuse=is_abuse,
            label=label,
            risk_score=round(risk_score, 4),
            severity=severity,
            evidence=evidence or ["No explicit abuse evidence found in configured forensic rules."],
            recommended_action=RECOMMENDED_ACTIONS.get(label, "Review this request in the forensic timeline."),
            model_confidence=round(confidence, 4),
        )

    def generate_evidence(self, row: dict[str, Any]) -> list[str]:
        evidence: list[str] = []
        endpoint = str(row.get("endpoint_template") or row.get("endpoint") or "")
        status_code = int(row.get("status_code") or 0)
        method = str(row.get("http_method") or "GET").upper()
        actual_role = str(row.get("actual_role") or row.get("jwt_role") or "missing")
        expected_role = str(row.get("expected_role") or "public")
        category_text = " ".join(
            str(row.get(key) or "")
            for key in ["abuse_category", "abuse_subcategory", "sequence_pattern", "jwt_error_reason"]
        ).lower()

        if "/auth/login" in endpoint and status_code == 401:
            evidence.append("Authentication attempt failed with HTTP 401.")
            if not parse_bool(row.get("jwt_present")):
                evidence.append("No valid JWT was associated with the failed authentication request.")

        if actual_role != expected_role and expected_role not in {"", "missing", "public"} and "/admin" in endpoint and status_code in {401, 403}:
            evidence.append(
                f"Actual role {actual_role} attempted admin function {endpoint} requiring {expected_role}."
            )
            evidence.append(f"Authorization result was {row.get('authorization_result', 'denied')}.")
        if "/admin" in endpoint and method in {"DELETE", "PATCH", "PUT", "POST"} and actual_role != expected_role:
            evidence.append(f"Privileged {method} operation was attempted by role {actual_role}.")

        cross_user = parse_bool(row.get("is_cross_user_object_access"))
        actor = row.get("jwt_sub")
        owner = row.get("object_owner_id")
        obj = row.get("object_id_accessed")
        if cross_user or (actor and owner and str(actor) != str(owner) and obj):
            evidence.append(f"Actor {actor or 'unknown'} accessed object {obj or 'unknown'} owned by {owner or 'unknown'}.")
            evidence.append("Cross-user object access was detected.")

        evidence.extend(jwt_evidence(row))
        if parse_bool(row.get("jwt_replay_detected")):
            previous_ip = row.get("jwt_replay_previous_source_ip") or "another source"
            previous_agent = row.get("jwt_replay_previous_user_agent") or "another User-Agent"
            evidence.append(f"JWT ID {row.get('jwt_jti') or 'unknown'} was reused from {previous_ip} / {previous_agent}.")
        if "signature_invalid" in category_text or "tamper" in category_text:
            evidence.append("JWT integrity failure indicates possible token tampering.")

        rate = float(row.get("request_rate_per_minute") or 0.0)
        sequence = str(row.get("sequence_pattern") or "")
        object_hits = self._count_object_endpoint_hits(sequence)
        if rate >= 120:
            evidence.append(f"High request rate observed: {rate:.2f} requests per minute.")
        if object_hits >= 5:
            evidence.append("Repeated object endpoint access appeared in the request sequence.")
        if self._looks_like_endpoint_enumeration(row):
            evidence.append("Sequential object identifier probing was observed with repeated object endpoint requests.")
        if parse_bool(row.get("sequence_suspicious")):
            evidence.append("Request sequence contained an abnormal endpoint transition pattern.")
        if "mass_assignment" in category_text:
            evidence.append("Request context indicates a mass-assignment attempt against sensitive fields.")
        if status_code == 401 and not parse_bool(row.get("jwt_valid")):
            evidence.append("Request was unauthorized and did not contain a valid JWT.")
        if "/admin" in endpoint and status_code in {401, 403} and expected_role == "admin":
            evidence.append("Endpoint belongs to an administrative function.")
        return _dedupe(evidence)

    def _infer_label_from_rules(self, row: dict[str, Any]) -> str:
        endpoint = str(row.get("endpoint_template") or "")
        status_code = int(row.get("status_code") or 0)
        method = str(row.get("http_method") or "GET").upper()
        jwt_present = parse_bool(row.get("jwt_present"))
        jwt_valid = parse_bool(row.get("jwt_valid"))
        reason = str(row.get("jwt_error_reason") or "").lower()
        category_text = " ".join(
            str(row.get(key) or "")
            for key in ["abuse_category", "abuse_subcategory", "sequence_pattern"]
        ).lower()

        if "/auth/login" in endpoint and status_code == 401 and jwt_valid is False:
            return "failed_authentication"
        if jwt_present and jwt_valid is False:
            if parse_bool(row.get("is_token_expired")):
                return "expired_token_usage"
            if "signature" in reason or "tamper" in reason:
                return "jwt_tampering"
            return "invalid_token_usage"
        if parse_bool(row.get("jwt_replay_detected")):
            return "jwt_replay"
        if "mass_assignment" in category_text:
            return "mass_assignment"
        if self._looks_like_data_exfiltration(row):
            return "data_exfiltration_pattern"
        if parse_bool(row.get("is_cross_user_object_access")):
            return "bola_idor"
        if self._looks_like_endpoint_enumeration(row):
            return "endpoint_enumeration"
        if self._looks_like_privilege_escalation(row, endpoint, method):
            return "privilege_escalation_attempt"
        if self._looks_like_suspicious_sequence(row):
            return "suspicious_request_sequence"
        if "/admin" in endpoint and status_code in {401, 403}:
            return "bfla"
        if float(row.get("request_rate_per_minute") or 0.0) >= 120:
            return "rate_limit_abuse"
        if parse_bool(row.get("sequence_suspicious")):
            return "suspicious_request_sequence"
        return "normal"

    def _looks_like_data_exfiltration(self, row: dict[str, Any]) -> bool:
        sequence = str(row.get("sequence_pattern") or "")
        object_hits = self._count_object_endpoint_hits(sequence)
        rate = float(row.get("request_rate_per_minute") or 0.0)
        index = int(float(row.get("sequence_index") or 0))
        object_type = str(row.get("object_type") or "").lower()
        return object_hits >= 5 and rate >= 120 and (index >= 20 or object_type in {"invoice", "order"})

    def _looks_like_endpoint_enumeration(self, row: dict[str, Any]) -> bool:
        endpoint = str(row.get("endpoint_template") or row.get("endpoint") or "")
        status_code = int(row.get("status_code") or 0)
        sequence = str(row.get("sequence_pattern") or "")
        rate = float(row.get("request_rate_per_minute") or 0.0)
        index = int(float(row.get("sequence_index") or 0))
        object_endpoint = any(token in endpoint for token in ["/orders", "/invoices", "{order_id}", "{invoice_id}"])
        return object_endpoint and status_code == 404 and (rate >= 60 or index >= 10 or sequence.count("order_") >= 2)

    def _looks_like_privilege_escalation(self, row: dict[str, Any], endpoint: str, method: str) -> bool:
        status_code = int(row.get("status_code") or 0)
        actual_role = str(row.get("actual_role") or row.get("jwt_role") or "missing")
        expected_role = str(row.get("expected_role") or "public")
        privileged_mutation = "/admin" in endpoint and method in {"DELETE", "PATCH", "PUT", "POST"}
        return privileged_mutation and actual_role != expected_role and status_code in {401, 403}

    def _looks_like_suspicious_sequence(self, row: dict[str, Any]) -> bool:
        sequence = str(row.get("sequence_pattern") or "")
        transitions = [part.strip() for part in sequence.replace("->", ">").split(">") if part.strip()]
        touches_admin = any("/admin" in part for part in transitions)
        touches_objects = sum(1 for part in transitions if any(token in part for token in ["/orders", "/invoices"]))
        return len(transitions) >= 4 and touches_admin and touches_objects >= 2

    def _count_object_endpoint_hits(self, sequence: str) -> int:
        transitions = [part.strip() for part in sequence.replace("->", ">").split(">") if part.strip()]
        return sum(1 for part in transitions if any(token in part for token in ["/orders", "/invoices"]))

    def _severity(self, row: dict[str, Any], label: str, evidence: list[str]) -> str:
        explicit = str(row.get("severity") or "").lower()
        if explicit in SEVERITY_RANK and explicit != "informational":
            return explicit
        if label in {"jwt_tampering", "jwt_replay", "bola_idor", "bfla", "privilege_escalation_attempt", "data_exfiltration_pattern"}:
            return "high"
        if label in {"rate_limit_abuse", "endpoint_enumeration", "suspicious_request_sequence", "mass_assignment"}:
            return "medium"
        if label in {"failed_authentication", "expired_token_usage", "invalid_token_usage"}:
            return "low"
        return "medium" if evidence else "informational"

    def _risk_score(self, label: str, severity: str, confidence: float, evidence: list[str]) -> float:
        base = SEVERITY_RANK.get(severity, 0.5)
        if label == "normal":
            base = min(base, 1.0 - confidence if confidence else 0.1)
        evidence_boost = min(0.15, 0.03 * len(evidence))
        return max(0.0, min(1.0, (base * 0.65) + (confidence * 0.3) + evidence_boost))


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            output.append(item)
    return output
