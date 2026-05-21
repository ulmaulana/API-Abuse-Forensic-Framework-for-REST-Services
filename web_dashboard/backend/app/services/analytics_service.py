from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import sys
from typing import Any

import pandas as pd

from app.services.live_event_service import live_event_rows

ROOT_DIR = Path(__file__).resolve().parents[4]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
DATASET_PATH = ROOT_DIR / "dataset" / "labeled_api_abuse_dataset.csv"
PREDICTIONS_PATH = ROOT_DIR / "reports" / "forensic_predictions.csv"

SEVERITY_WEIGHT = {
    "informational": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}

FULL_DATASET_COLUMNS = [
    "timestamp",
    "request_id",
    "event_id",
    "simulated_source_ip",
    "source_ip",
    "actual_client_ip",
    "user_agent",
    "http_method",
    "endpoint_template",
    "status_code",
    "response_size",
    "latency_ms",
    "jwt_sub",
    "jwt_role",
    "jwt_jti",
    "jwt_valid",
    "jwt_error_reason",
    "expected_role",
    "actual_role",
    "object_id_accessed",
    "object_owner_id",
    "sequence_index",
    "previous_endpoint",
    "next_endpoint",
    "sequence_pattern",
    "request_rate_per_minute",
    "label",
    "severity",
]

FULL_PREDICTION_COLUMNS = [
    "timestamp",
    "request_id",
    "event_id",
    "simulated_source_ip",
    "source_ip",
    "user_agent",
    "http_method",
    "endpoint_template",
    "status_code",
    "jwt_sub",
    "jwt_role",
    "jwt_jti",
    "jwt_valid",
    "jwt_error_reason",
    "expected_role",
    "actual_role",
    "object_id_accessed",
    "object_owner_id",
    "sequence_index",
    "previous_endpoint",
    "next_endpoint",
    "sequence_pattern",
    "request_rate_per_minute",
    "label",
    "severity",
    "predicted_label",
    "predicted_severity",
    "risk_score",
    "model_confidence",
    "evidence",
    "predicted_recommended_action",
]


def load_full_analytics() -> dict[str, Any]:
    live = _load_live_frame()
    dataset_payload = _select_columns(live, FULL_DATASET_COLUMNS)
    prediction_payload = _select_columns(live, FULL_PREDICTION_COLUMNS)
    return {
        "dataset_rows": _records(dataset_payload),
        "prediction_rows": _records(prediction_payload),
        "meta": _summary_meta(live, live),
    }


def load_dashboard_analytics() -> dict[str, Any]:
    working = _load_live_frame()
    label_col = _label_col(working)
    severity_col = _severity_col(working)

    normal = int((working[label_col] == "normal").sum()) if label_col in working else 0
    abnormal = int(len(working) - normal)
    risk = pd.to_numeric(working.get("risk_score", pd.Series(dtype=float)), errors="coerce").fillna(0)

    return {
        "meta": _summary_meta(working, working),
        "kpis": {
            "total_events": int(len(working)),
            "normal_events": normal,
            "abnormal_events": abnormal,
            "high_severity_events": int(working.get(severity_col, pd.Series(dtype=str)).isin(["high", "critical"]).sum()),
            "average_risk_score": round(float(risk.mean()) if len(risk) else 0.0, 4),
            "unique_actors": int(working.get("jwt_sub", pd.Series(dtype=object)).nunique(dropna=True)),
            "unique_source_ips": int(_source_ip_series(working).nunique(dropna=True)),
            "unique_endpoints": int(working.get("endpoint_template", pd.Series(dtype=object)).nunique(dropna=True)),
        },
        "label_distribution": _counts(working, label_col),
        "severity_distribution": _counts(working, severity_col),
        "normal_abnormal": [
            {"name": "normal", "value": normal},
            {"name": "abnormal", "value": abnormal},
        ],
        "trend": _time_trend(working, label_col, severity_col),
        "top_endpoints": _top(working, "endpoint_template", 15),
        "top_source_ips": _top_series(_source_ip_series(working), 12),
        "top_actors": _top(working, "jwt_sub", 12),
        "top_status_codes": _top(working, "status_code", 10),
        "risk_histogram": _risk_histogram(risk),
        "endpoint_label_heatmap": _heatmap(working, "endpoint_template", label_col, 12, 12),
        "status_label_heatmap": _heatmap(working, "status_code", label_col, 10, 12),
    }


def load_correlation_graph() -> dict[str, Any]:
    working = _load_live_frame()
    if working.empty:
        return _empty_graph()
    label_col = _label_col(working)
    severity_col = _severity_col(working)
    risk = pd.to_numeric(working.get("risk_score", pd.Series(dtype=float)), errors="coerce").fillna(0)
    working = working.assign(_risk=risk)
    working["_severity_rank"] = working.get(severity_col, pd.Series(dtype=str)).map(SEVERITY_WEIGHT).fillna(0)
    working["_is_abuse"] = working.get(label_col, pd.Series(dtype=str)) != "normal"
    ranked = working.sort_values(["_is_abuse", "_severity_rank", "_risk"], ascending=False)
    groups = []
    for column, per_group in [(label_col, 55), ("endpoint_template", 35), ("jwt_sub", 45), ("simulated_source_ip", 45)]:
        if column in ranked.columns:
            groups.append(ranked.groupby(column, dropna=False).head(per_group))
    groups.append(ranked.head(300))
    if groups:
        dedupe_cols = [col for col in ["timestamp", "request_id", "endpoint_template", "jwt_sub", "jwt_jti", label_col] if col in ranked.columns]
        selected = pd.concat(groups, ignore_index=True)
        if dedupe_cols:
            selected = selected.drop_duplicates(subset=dedupe_cols)
        selected = selected.head(1100)
    else:
        selected = ranked.head(850)

    nodes: dict[str, dict[str, Any]] = {}
    edges: Counter[tuple[str, str]] = Counter()

    def add_node(kind: str, value: Any, label: str | None = None) -> str | None:
        if pd.isna(value) or value in {"", None, "nan"}:
            return None
        text = str(value)
        node_id = f"{kind}:{text}"
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "name": label or text,
                "category": kind,
                "symbolSize": _symbol_size(kind),
                "value": 1,
            }
        else:
            nodes[node_id]["value"] += 1
            nodes[node_id]["symbolSize"] = min(58, nodes[node_id]["symbolSize"] + 0.15)
        return node_id

    for row in selected.to_dict(orient="records"):
        actor = add_node("actor", row.get("jwt_sub") or "anonymous")
        token = add_node("token", row.get("jwt_jti") or "no-token")
        ip = add_node("source_ip", row.get("simulated_source_ip") or row.get("source_ip") or row.get("actual_client_ip"))
        agent = add_node("user_agent", _short(row.get("user_agent"), 44))
        endpoint = add_node("endpoint", row.get("endpoint_template"))
        obj = add_node("object", row.get("object_id_accessed") or row.get("object_owner_id"))
        label = add_node("label", row.get(label_col))

        chain = [actor, token, ip, agent, endpoint, obj, label]
        chain = [item for item in chain if item]
        for source, target in zip(chain, chain[1:]):
            edges[(source, target)] += 1

    links = [
        {"source": source, "target": target, "value": weight}
        for (source, target), weight in edges.most_common(1500)
    ]
    return {
        "nodes": list(nodes.values()),
        "links": links,
        "categories": [
            {"name": "actor"},
            {"name": "token"},
            {"name": "source_ip"},
            {"name": "user_agent"},
            {"name": "endpoint"},
            {"name": "object"},
            {"name": "label"},
        ],
    }


def load_timeline() -> dict[str, Any]:
    working = _load_live_frame()
    label_col = _label_col(working)
    severity_col = _severity_col(working)
    if "timestamp" in working:
        working["_ts"] = pd.to_datetime(working["timestamp"], errors="coerce", utc=True)
        working = working.sort_values("_ts")
    risk = pd.to_numeric(working.get("risk_score", pd.Series(dtype=float)), errors="coerce").fillna(0)
    working = working.assign(risk_score=risk)
    cols = [
        "timestamp",
        "request_id",
        "jwt_sub",
        "jwt_jti",
        "simulated_source_ip",
        "source_ip",
        "user_agent",
        "http_method",
        "endpoint_template",
        "status_code",
        "sequence_index",
        "previous_endpoint",
        "next_endpoint",
        "sequence_pattern",
        "request_rate_per_minute",
        label_col,
        severity_col,
        "risk_score",
        "model_confidence",
        "evidence",
        "predicted_recommended_action",
    ]
    available = [col for col in cols if col in working.columns]
    events = working[available].tail(2500).rename(
        columns={label_col: "label", severity_col: "severity"}
    )
    return {"events": _records(events)}


def _load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATASET_PATH, low_memory=False)


def _load_predictions() -> pd.DataFrame:
    if not PREDICTIONS_PATH.exists():
        return pd.DataFrame()
    return pd.read_csv(PREDICTIONS_PATH, low_memory=False)


def _load_live_frame() -> pd.DataFrame:
    return pd.DataFrame(live_event_rows())


def _analysis_frame(dataset: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    if predictions.empty:
        return dataset.copy()
    merged = dataset.copy().reset_index(drop=True)
    pred = predictions.copy().reset_index(drop=True)
    for col in pred.columns:
        if col in merged.columns and col not in {"request_id", "timestamp"}:
            merged[f"prediction_{col}"] = pred[col]
        else:
            merged[col] = pred[col]
    return merged


def _summary_meta(dataset: pd.DataFrame, predictions: pd.DataFrame) -> dict[str, Any]:
    return {
        "dataset_rows": int(len(dataset)),
        "prediction_rows": int(len(predictions)),
        "dataset_columns": int(len(dataset.columns)),
        "has_predictions": not predictions.empty,
        "source": "live_simulation",
    }


def _empty_graph() -> dict[str, Any]:
    return {
        "nodes": [],
        "links": [],
        "categories": [
            {"name": "actor"},
            {"name": "token"},
            {"name": "source_ip"},
            {"name": "user_agent"},
            {"name": "endpoint"},
            {"name": "object"},
            {"name": "label"},
        ],
    }


def _label_col(df: pd.DataFrame) -> str:
    return "predicted_label" if "predicted_label" in df.columns else "label"


def _severity_col(df: pd.DataFrame) -> str:
    return "predicted_severity" if "predicted_severity" in df.columns else "severity"


def _counts(df: pd.DataFrame, column: str) -> list[dict[str, Any]]:
    if column not in df:
        return []
    counts = df[column].fillna("missing").astype(str).value_counts()
    return [{"name": str(label), "value": int(count)} for label, count in counts.items()]


def _top(df: pd.DataFrame, column: str, limit: int) -> list[dict[str, Any]]:
    if column not in df:
        return []
    return _top_series(df[column], limit)


def _top_series(series: pd.Series, limit: int) -> list[dict[str, Any]]:
    counts = series.fillna("missing").astype(str).value_counts().head(limit)
    return [{"name": str(label), "value": int(count)} for label, count in counts.items()]


def _source_ip_series(df: pd.DataFrame) -> pd.Series:
    for col in ["simulated_source_ip", "source_ip", "actual_client_ip"]:
        if col in df:
            return df[col]
    return pd.Series(dtype=object)


def _time_trend(df: pd.DataFrame, label_col: str, severity_col: str) -> list[dict[str, Any]]:
    if "timestamp" not in df:
        return []
    work = df.copy()
    work["_bucket"] = pd.to_datetime(work["timestamp"], errors="coerce", utc=True).dt.floor("min")
    work = work.dropna(subset=["_bucket"])
    if work.empty:
        return []
    grouped = work.groupby("_bucket")
    rows = []
    for bucket, group in grouped:
        labels = group.get(label_col, pd.Series(dtype=str)).astype(str)
        severities = group.get(severity_col, pd.Series(dtype=str)).astype(str)
        rows.append(
            {
                "time": bucket.isoformat(),
                "total": int(len(group)),
                "normal": int((labels == "normal").sum()),
                "abnormal": int((labels != "normal").sum()),
                "high": int(severities.isin(["high", "critical"]).sum()),
            }
        )
    return rows


def _risk_histogram(risk: pd.Series) -> list[dict[str, Any]]:
    bins = [0, 0.2, 0.4, 0.6, 0.8, 1.01]
    labels = ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"]
    cut = pd.cut(risk.clip(0, 1), bins=bins, labels=labels, include_lowest=True, right=False)
    counts = cut.value_counts().reindex(labels, fill_value=0)
    return [{"name": str(label), "value": int(count)} for label, count in counts.items()]


def _heatmap(df: pd.DataFrame, row_col: str, col_col: str, row_limit: int, col_limit: int) -> dict[str, Any]:
    if row_col not in df or col_col not in df:
        return {"x": [], "y": [], "values": []}
    top_rows = df[row_col].fillna("missing").astype(str).value_counts().head(row_limit).index.tolist()
    top_cols = df[col_col].fillna("missing").astype(str).value_counts().head(col_limit).index.tolist()
    pivot = (
        df.assign(_row=df[row_col].fillna("missing").astype(str), _col=df[col_col].fillna("missing").astype(str))
        .query("_row in @top_rows and _col in @top_cols")
        .pivot_table(index="_row", columns="_col", aggfunc="size", fill_value=0)
        .reindex(index=top_rows, columns=top_cols, fill_value=0)
    )
    values = []
    for y_index, row_name in enumerate(top_rows):
        for x_index, col_name in enumerate(top_cols):
            values.append([x_index, y_index, int(pivot.loc[row_name, col_name])])
    return {"x": top_cols, "y": top_rows, "values": values}


def _symbol_size(kind: str) -> float:
    return {
        "actor": 34,
        "token": 24,
        "source_ip": 30,
        "user_agent": 20,
        "endpoint": 28,
        "object": 22,
        "label": 36,
    }.get(kind, 22)


def _short(value: Any, limit: int) -> str:
    if pd.isna(value) or value in {"", None}:
        return "missing"
    text = str(value)
    return text if len(text) <= limit else f"{text[: limit - 1]}..."


def _records(df: pd.DataFrame, max_text: int = 260) -> list[dict[str, Any]]:
    clean = df.copy()
    for col in clean.columns:
        if pd.api.types.is_datetime64_any_dtype(clean[col]):
            clean[col] = clean[col].astype(str)
        elif clean[col].dtype == object:
            clean[col] = clean[col].map(lambda value: _truncate(value, max_text))
    clean = clean.replace({pd.NA: None})
    clean = clean.where(pd.notnull(clean), None)
    return clean.to_dict(orient="records")


def _select_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    if df.empty:
        return df
    available = [col for col in columns if col in df.columns]
    return df[available].copy()


def _truncate(value: Any, limit: int) -> Any:
    if not isinstance(value, str):
        return value
    return value if len(value) <= limit else f"{value[: limit - 1]}..."
