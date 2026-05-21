from __future__ import annotations

from pathlib import Path

import joblib

from api_abuse_forensics.evaluator import evaluate_saved_model


DATASET_PATH = Path("dataset/labeled_api_abuse_dataset.csv")
MODELS = {
    "Binary": Path("models/binary_classifier.pkl"),
    "Multiclass": Path("models/multiclass_classifier.pkl"),
}


def print_metrics(name: str, model_path: Path) -> None:
    if not model_path.exists():
        print(f"{name} model tidak ditemukan: {model_path}")
        print("Jalankan training dulu:")
        print("  python examples/train_binary.py")
        print("  python examples/train_multiclass.py")
        return

    bundle = joblib.load(model_path)
    model_name = bundle.get("best_model_name", "unknown") if isinstance(bundle, dict) else type(bundle).__name__

    metrics = evaluate_saved_model(
        model_path=model_path,
        dataset_path=DATASET_PATH,
    )

    print("=" * 80)
    print(f"{name} Model")
    print("=" * 80)
    print(f"Model Name         : {model_name}")
    print(f"Task               : {metrics['task']}")
    print(f"Accuracy           : {metrics['accuracy']:.4f}")
    print(f"Weighted Precision : {metrics['weighted_precision']:.4f}")
    print(f"Weighted Recall    : {metrics['weighted_recall']:.4f}")
    print(f"Weighted F1-score  : {metrics['weighted_f1']:.4f}")
    print()
    print("Classification Report:")
    print(metrics["classification_report"])
    print()
    print("Labels:")
    print(", ".join(metrics["labels"]))
    print()
    print("Confusion Matrix:")
    for row in metrics["confusion_matrix"]:
        print(row)
    print()


def main() -> None:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {DATASET_PATH}")

    for name, model_path in MODELS.items():
        print_metrics(name, model_path)


if __name__ == "__main__":
    main()
