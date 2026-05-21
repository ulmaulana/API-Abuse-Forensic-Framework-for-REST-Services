from __future__ import annotations

from pathlib import Path

import pandas as pd


def build_timeline(df: pd.DataFrame, output_path: str | Path | None = None) -> pd.DataFrame:
    columns = [
        "timestamp",
        "request_id",
        "jwt_sub",
        "simulated_source_ip",
        "user_agent",
        "http_method",
        "endpoint_template",
        "status_code",
        "label",
        "severity",
        "evidence_reason",
    ]
    available = [col for col in columns if col in df.columns]
    timeline = df[available].copy().sort_values("timestamp") if "timestamp" in df.columns else df[available].copy()
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        timeline.to_csv(output_path, index=False)
    return timeline
