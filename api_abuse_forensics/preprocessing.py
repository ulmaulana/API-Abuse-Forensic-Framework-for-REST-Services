from __future__ import annotations

from typing import Iterable

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from api_abuse_forensics.config import (
    CATEGORICAL_FEATURES,
    EXCLUDED_TRAINING_COLUMNS,
    NUMERIC_FEATURES,
)


def select_feature_columns(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = [col for col in NUMERIC_FEATURES if col in df.columns]
    categorical = [col for col in CATEGORICAL_FEATURES if col in df.columns]
    selected = set(numeric + categorical)
    leaked = selected.intersection(EXCLUDED_TRAINING_COLUMNS)
    if leaked:
        raise ValueError(f"Training feature selection contains excluded columns: {sorted(leaked)}")
    if not selected:
        raise ValueError("No configured model features are present in the dataframe.")
    return numeric, categorical


def prepare_model_input(
    df: pd.DataFrame,
    numeric_features: Iterable[str],
    categorical_features: Iterable[str],
) -> pd.DataFrame:
    prepared = pd.DataFrame(index=df.index)
    for col in numeric_features:
        prepared[col] = pd.to_numeric(df[col], errors="coerce") if col in df.columns else pd.NA
    for col in categorical_features:
        if col in df.columns:
            prepared[col] = df[col].astype("string").fillna("missing")
        else:
            prepared[col] = "missing"
    return prepared


def build_preprocessor(numeric_features: list[str], categorical_features: list[str]) -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                    max_categories=80,
                ),
            ),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, numeric_features),
            ("cat", categorical_pipeline, categorical_features),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
