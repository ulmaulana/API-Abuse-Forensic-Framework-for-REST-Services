from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import sys
from typing import Any

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[4]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api_abuse_forensics import AbuseDetector

MODEL_PATH = ROOT_DIR / "models" / "multiclass_classifier.pkl"
DATASET_PATH = ROOT_DIR / "dataset" / "labeled_api_abuse_dataset.csv"


@lru_cache(maxsize=1)
def get_detector() -> AbuseDetector:
    return AbuseDetector(MODEL_PATH)


def analyze_event(event: dict[str, Any]) -> dict[str, Any]:
    result = get_detector().analyze_event(event)
    return result.to_dict()


def analyze_event_with_context(event: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    detector = get_detector()
    result = detector.analyze_event(event)
    return result.to_dict(), detector.last_correlated_event or event


def analyze_rows(rows: list[dict[str, Any]], limit: int = 250) -> list[dict[str, Any]]:
    if not rows:
        return []
    frame = pd.DataFrame(rows[: max(1, min(limit, 1000))])
    analyzed = get_detector().analyze_dataframe(frame)
    return analyzed.replace({pd.NA: None}).where(pd.notnull(analyzed), None).to_dict(orient="records")
