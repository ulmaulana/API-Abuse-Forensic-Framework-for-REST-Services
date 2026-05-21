from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from api_abuse_forensics.feature_builder import normalize_event, parse_timestamp


@dataclass
class SequenceAnalyzer:
    rate_window_seconds: int = 60
    high_rate_threshold: float = 120.0
    _history: dict[str, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    _token_contexts: dict[str, set[tuple[str, str]]] = field(default_factory=lambda: defaultdict(set))

    def actor_key(self, event: dict[str, Any]) -> str:
        row = normalize_event(event)
        parts = [
            row.get("jwt_sub") or "anon",
            row.get("jwt_jti") or "no-token",
            row.get("simulated_source_ip") or row.get("source_ip") or "no-ip",
            row.get("user_agent") or "no-agent",
        ]
        return "|".join(str(part) for part in parts)

    def correlate_event(self, event: dict[str, Any]) -> dict[str, Any]:
        row = normalize_event(event)
        key = self.actor_key(row)
        history = self._history[key]
        timestamp = parse_timestamp(row.get("timestamp"))
        previous = history[-1] if history else None

        computed_sequence_index = len(history) + 1
        row["sequence_index"] = max(_as_int(row.get("sequence_index"), 1), computed_sequence_index)

        computed_previous = previous.get("endpoint_template") if previous else "missing"
        row["previous_endpoint"] = (
            row.get("previous_endpoint")
            if _has_value(row.get("previous_endpoint")) and row.get("previous_endpoint") != "missing"
            else computed_previous
        )
        if previous and timestamp:
            previous_ts = parse_timestamp(previous.get("timestamp"))
            delta = (timestamp - previous_ts).total_seconds() if previous_ts else 0.0
            computed_delta = max(0.0, delta)
        else:
            computed_delta = 0.0
        row["delta_time_from_previous"] = max(_as_float(row.get("delta_time_from_previous"), 0.0), computed_delta)

        recent_count = 1
        if timestamp:
            for item in reversed(history):
                item_ts = parse_timestamp(item.get("timestamp"))
                if not item_ts:
                    continue
                if (timestamp - item_ts).total_seconds() <= self.rate_window_seconds:
                    recent_count += 1
                else:
                    break
        computed_rate = float(recent_count * 60 / self.rate_window_seconds)
        row["request_rate_per_minute"] = max(_as_float(row.get("request_rate_per_minute"), 0.0), computed_rate)
        computed_pattern = [item.get("endpoint_template", "missing") for item in history[-9:]] + [
            row.get("endpoint_template", "missing")
        ]
        explicit_pattern = str(row.get("sequence_pattern") or "")
        if explicit_pattern and explicit_pattern not in {"missing", str(row.get("endpoint_template", ""))}:
            pattern = _split_pattern(explicit_pattern)
            row["sequence_pattern"] = explicit_pattern
        else:
            pattern = computed_pattern
            row["sequence_pattern"] = " > ".join(pattern)

        token_id = row.get("jwt_jti")
        if token_id:
            context = (
                str(row.get("simulated_source_ip") or row.get("source_ip") or "no-ip"),
                str(row.get("user_agent") or "no-agent"),
            )
            previous_contexts = self._token_contexts[str(token_id)]
            if previous_contexts and context not in previous_contexts:
                row["jwt_replay_detected"] = True
                first_ip, first_agent = sorted(previous_contexts)[0]
                row["jwt_replay_previous_source_ip"] = first_ip
                row["jwt_replay_previous_user_agent"] = first_agent
            previous_contexts.add(context)

        row["sequence_suspicious"] = self.is_suspicious_pattern(row, pattern)
        history.append(row)
        return row

    def analyze_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df.copy()
        work = df.copy()
        if "source_ip" not in work.columns and "simulated_source_ip" in work.columns:
            work["source_ip"] = work["simulated_source_ip"]
        key_cols = [
            col
            for col in ["jwt_sub", "jwt_jti", "source_ip", "simulated_source_ip", "user_agent"]
            if col in work.columns
        ]
        if not key_cols:
            key_cols = ["user_agent"] if "user_agent" in work.columns else []
        work["_sequence_sort_ts"] = pd.to_datetime(work.get("timestamp"), errors="coerce", utc=True)
        work = work.sort_values(key_cols + ["_sequence_sort_ts"] if key_cols else ["_sequence_sort_ts"])
        group_key = work[key_cols].astype("string").fillna("missing").agg("|".join, axis=1) if key_cols else "all"
        work["_actor_key"] = group_key
        work["sequence_index"] = work.groupby("_actor_key").cumcount() + 1
        work["previous_endpoint"] = work.groupby("_actor_key")["endpoint_template"].shift(1).fillna("missing")
        work["next_endpoint"] = work.groupby("_actor_key")["endpoint_template"].shift(-1).fillna("missing")
        previous_ts = work.groupby("_actor_key")["_sequence_sort_ts"].shift(1)
        work["delta_time_from_previous"] = (
            (work["_sequence_sort_ts"] - previous_ts).dt.total_seconds().fillna(0).clip(lower=0)
        )
        work["request_rate_per_minute"] = work.groupby("_actor_key")["_sequence_sort_ts"].transform(
            lambda values: _rolling_rate(values, self.rate_window_seconds)
        )
        work["sequence_suspicious"] = work.apply(
            lambda row: self.is_suspicious_pattern(row.to_dict(), str(row.get("sequence_pattern", "")).split(" > ")),
            axis=1,
        )
        return work.drop(columns=["_sequence_sort_ts", "_actor_key"])

    def is_suspicious_pattern(self, row: dict[str, Any], pattern: list[str]) -> bool:
        endpoint = str(row.get("endpoint_template", ""))
        high_rate = float(row.get("request_rate_per_minute") or 0) >= self.high_rate_threshold
        object_reads = sum(1 for item in pattern if any(token in item for token in ["/orders", "/invoices"]))
        admin_probe = "/admin" in endpoint and int(row.get("status_code") or 0) in {401, 403, 404}
        many_unique = len(set(pattern)) >= 6 and len(pattern) >= 8
        return high_rate or object_reads >= 6 or admin_probe or many_unique


def _rolling_rate(values: pd.Series, window_seconds: int) -> pd.Series:
    result = []
    for current in values:
        if pd.isna(current):
            result.append(0.0)
            continue
        lower = current - pd.Timedelta(seconds=window_seconds)
        count = ((values >= lower) & (values <= current)).sum()
        result.append(float(count * 60 / window_seconds))
    return pd.Series(result, index=values.index)


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_int(value: Any, default: int) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _has_value(value: Any) -> bool:
    return value is not None and str(value).strip().lower() not in {"", "nan", "none"}


def _split_pattern(pattern: str) -> list[str]:
    separator = ">" if ">" in pattern else "->"
    if separator not in pattern:
        return [pattern]
    return [part.strip() for part in pattern.split(separator) if part.strip()]
