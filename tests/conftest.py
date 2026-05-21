from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from api_abuse_forensics.data_loader import load_dataset


@pytest.fixture(scope="session")
def dataset_path() -> str:
    return "dataset/labeled_api_abuse_dataset.csv"


@pytest.fixture(scope="session")
def dataset_df(dataset_path: str) -> pd.DataFrame:
    return load_dataset(dataset_path)


@pytest.fixture()
def balanced_dataset_path(tmp_path: Path, dataset_df: pd.DataFrame) -> Path:
    sample = dataset_df.groupby("label", group_keys=False).head(30)
    path = tmp_path / "balanced_sample.csv"
    sample.to_csv(path, index=False)
    return path
