from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from api_abuse_forensics.config import DEFAULT_DATASET_PATH, SUPPORTED_LABELS


class DatasetLoadError(ValueError):
    """Raised when a dataset file cannot satisfy the framework contract."""


def load_dataset(path: str | Path = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    dataset_path = Path(path)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")
    df = pd.read_csv(dataset_path, low_memory=False)
    validate_dataset(df)
    return df


def validate_dataset(df: pd.DataFrame) -> None:
    required = {"label", "timestamp", "request_id", "endpoint_template", "status_code"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise DatasetLoadError(f"Dataset is missing required columns: {missing}")
    if df.empty:
        raise DatasetLoadError("Dataset is empty.")
    unknown_labels = sorted(set(df["label"].dropna().unique()) - set(SUPPORTED_LABELS))
    if unknown_labels:
        raise DatasetLoadError(f"Dataset contains unsupported labels: {unknown_labels}")


def load_metadata(path: str | Path = "dataset/dataset_metadata.json") -> dict[str, Any]:
    metadata_path = Path(path)
    if not metadata_path.exists():
        return {}
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def load_supporting_text(path: str | Path) -> str:
    text_path = Path(path)
    if not text_path.exists():
        return ""
    return text_path.read_text(encoding="utf-8")
