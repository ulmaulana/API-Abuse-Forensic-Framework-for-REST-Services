from api_abuse_forensics.config import SUPPORTED_LABELS
from api_abuse_forensics.data_loader import load_dataset, load_metadata


def test_dataset_loading(dataset_path):
    df = load_dataset(dataset_path)
    assert not df.empty
    assert "label" in df.columns
    assert set(df["label"].unique()).issubset(set(SUPPORTED_LABELS))


def test_metadata_loading():
    metadata = load_metadata()
    assert metadata["total_rows"] >= 1500
    assert "label_distribution" in metadata
