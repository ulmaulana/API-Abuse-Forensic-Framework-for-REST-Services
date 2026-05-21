import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api_abuse_forensics import ModelTrainer


if __name__ == "__main__":
    result = ModelTrainer().train_multiclass("dataset/labeled_api_abuse_dataset.csv")
    print(result.to_dict())
