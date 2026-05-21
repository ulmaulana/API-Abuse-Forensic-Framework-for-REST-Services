import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api_abuse_forensics import ForensicPipeline


if __name__ == "__main__":
    analyzed = ForensicPipeline().run_dataset_analysis("dataset/labeled_api_abuse_dataset.csv", "reports")
    print(f"Analyzed {len(analyzed)} events")
