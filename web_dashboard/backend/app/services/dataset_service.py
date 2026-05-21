from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[4]
DATASET_PATH = ROOT_DIR / "dataset" / "labeled_api_abuse_dataset.csv"
PREDICTIONS_PATH = ROOT_DIR / "reports" / "forensic_predictions.csv"


def load_summary() -> dict[str, Any]:
    df = pd.read_csv(DATASET_PATH, low_memory=False)
    label_counts = df["label"].value_counts().to_dict() if "label" in df.columns else {}
    normal = int(label_counts.get("normal", 0))
    abnormal = int(len(df) - normal)

    recent = []
    high_severity = 0
    avg_risk = 0.0
    severity_counts: dict[str, int] = {}
    if PREDICTIONS_PATH.exists():
        pred = pd.read_csv(PREDICTIONS_PATH, low_memory=False)
        if "risk_score" in pred.columns:
            avg_risk = float(pred["risk_score"].fillna(0).mean())
        severity_col = "predicted_severity" if "predicted_severity" in pred.columns else "severity"
        if severity_col in pred.columns:
            severity_counts = {str(k): int(v) for k, v in pred[severity_col].value_counts().to_dict().items()}
            high_severity = int(pred[severity_col].isin(["high", "critical"]).sum())
        columns = [
            "timestamp",
            "http_method",
            "endpoint_template",
            "status_code",
            "label",
            "predicted_label",
            "risk_score",
            "predicted_severity",
            "model_confidence",
        ]
        available = [col for col in columns if col in pred.columns]
        recent = (
            pred[available]
            .tail(25)
            .replace({pd.NA: None})
            .where(pd.notnull(pred[available].tail(25)), None)
            .to_dict(orient="records")
        )

    sample_columns = [
        "timestamp",
        "simulated_source_ip",
        "user_agent",
        "http_method",
        "endpoint_template",
        "status_code",
        "jwt_sub",
        "jwt_role",
        "jwt_valid",
        "sequence_index",
        "request_rate_per_minute",
        "label",
        "severity",
    ]
    available_sample = [col for col in sample_columns if col in df.columns]
    samples = (
        df[available_sample]
        .head(150)
        .replace({pd.NA: None})
        .where(pd.notnull(df[available_sample].head(150)), None)
        .to_dict(orient="records")
    )

    return {
        "total_events": int(len(df)),
        "total_columns": int(len(df.columns)),
        "normal_events": normal,
        "abnormal_events": abnormal,
        "high_severity_events": high_severity,
        "average_risk_score": round(avg_risk, 4),
        "label_distribution": [{"label": str(k), "count": int(v)} for k, v in label_counts.items()],
        "severity_distribution": [{"severity": str(k), "count": int(v)} for k, v in severity_counts.items()],
        "recent_detections": recent,
        "sample_events": samples,
    }

