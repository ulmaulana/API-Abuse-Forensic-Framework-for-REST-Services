from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support

from api_abuse_forensics.data_loader import load_dataset
from api_abuse_forensics.feature_builder import normalize_dataframe
from api_abuse_forensics.preprocessing import prepare_model_input


def evaluate_saved_model(model_path: str | Path, dataset_path: str | Path) -> dict[str, Any]:
    bundle = joblib.load(model_path)
    model = bundle["model"] if isinstance(bundle, dict) else bundle
    task = bundle.get("task", "multiclass") if isinstance(bundle, dict) else "multiclass"
    numeric = bundle.get("numeric_features", []) if isinstance(bundle, dict) else []
    categorical = bundle.get("categorical_features", []) if isinstance(bundle, dict) else []
    feature_columns = bundle.get("feature_columns", numeric + categorical) if isinstance(bundle, dict) else []

    df = normalize_dataframe(load_dataset(dataset_path))
    y_true = df["label"].map(lambda value: "normal" if value == "normal" else "abnormal") if task == "binary" else df["label"]
    X = prepare_model_input(df, numeric or feature_columns, categorical)
    y_pred = model.predict(X)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )
    labels = sorted(pd.Series(y_true).dropna().unique().tolist())
    return {
        "task": task,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "weighted_precision": float(precision),
        "weighted_recall": float(recall),
        "weighted_f1": float(f1),
        "classification_report": classification_report(y_true, y_pred, zero_division=0),
        "classification_report_dict": classification_report(y_true, y_pred, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        "labels": labels,
    }
