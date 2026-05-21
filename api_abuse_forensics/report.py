from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from api_abuse_forensics.config import DEFAULT_DATASET_PATH, DEFAULT_REPORT_DIR
from api_abuse_forensics.data_loader import load_dataset, load_metadata
from api_abuse_forensics.detector import AbuseDetector
from api_abuse_forensics.evaluator import evaluate_saved_model
from api_abuse_forensics.timeline import build_timeline


class ReportGenerator:
    def __init__(self, output_dir: str | Path = DEFAULT_REPORT_DIR) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_dataset_summary(self, df: pd.DataFrame) -> Path:
        label_counts = df["label"].value_counts()
        normal_count = int((df["label"] == "normal").sum())
        abnormal_count = int((df["label"] != "normal").sum())
        lines = [
            "# Dataset Summary",
            "",
            f"- Total rows: {len(df)}",
            f"- Total columns: {len(df.columns)}",
            f"- Normal rows: {normal_count}",
            f"- Abnormal rows: {abnormal_count}",
            "",
            "## Label Distribution",
            "",
        ]
        lines.extend(f"- {label}: {count}" for label, count in label_counts.items())
        lines.extend(
            [
                "",
                "## Forensic Correlation",
                "",
                "The dataset combines access log attributes, JWT claim validation fields, object ownership context, authorization outcomes, and request sequence features. This allows the framework to connect a model prediction to explicit forensic evidence such as role mismatch, invalid JWT state, cross-user object access, and high-rate request patterns.",
            ]
        )
        path = self.output_dir / "dataset_summary.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def generate_classification_report(
        self,
        task: str,
        model_name: str,
        metrics: dict[str, Any],
        bundle: dict[str, Any] | None = None,
    ) -> Path:
        title = "Binary Classification Report" if task == "binary" else "Multiclass Classification Report"
        path = self.output_dir / f"{task}_classification_report.md"
        lines = [
            f"# {title}",
            "",
            f"- Selected model: {model_name}",
            f"- Accuracy: {metrics['accuracy']:.4f}",
            f"- Weighted precision: {metrics['weighted_precision']:.4f}",
            f"- Weighted recall: {metrics['weighted_recall']:.4f}",
            f"- Weighted F1-score: {metrics['weighted_f1']:.4f}",
            "",
            "## Classification Report",
            "",
            "```txt",
            metrics["classification_report"],
            "```",
            "",
            "## Confusion Matrix Interpretation",
            "",
            "Rows represent actual labels and columns represent predicted labels. Off-diagonal values indicate requests that need closer review because the model confused one abuse behavior with another.",
        ]
        if bundle:
            lines.extend(
                [
                    "",
                    "## Features Used",
                    "",
                    f"- Numeric: {', '.join(bundle.get('numeric_features', []))}",
                    f"- Categorical: {', '.join(bundle.get('categorical_features', []))}",
                ]
            )
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def generate_confusion_matrix(self, task: str, matrix: list[list[int]], labels: list[str]) -> Path:
        plt.figure(figsize=(max(7, len(labels) * 0.7), max(5, len(labels) * 0.55)))
        sns.heatmap(pd.DataFrame(matrix, index=labels, columns=labels), annot=True, fmt="d", cmap="Blues")
        plt.title(f"{task.title()} Confusion Matrix")
        plt.xlabel("Predicted label")
        plt.ylabel("Actual label")
        plt.tight_layout()
        path = self.output_dir / f"confusion_matrix_{task}.png"
        plt.savefig(path, dpi=150)
        plt.close()
        return path

    def generate_feature_importance(self, bundle: dict[str, Any]) -> Path:
        model = bundle["model"]
        classifier = model.named_steps["classifier"]
        preprocessor = model.named_steps["preprocessor"]
        try:
            feature_names = list(preprocessor.get_feature_names_out())
        except Exception:
            feature_names = bundle.get("feature_columns", [])

        if hasattr(classifier, "feature_importances_"):
            values = classifier.feature_importances_
        elif hasattr(classifier, "coef_"):
            values = abs(classifier.coef_).mean(axis=0)
        else:
            values = []

        if len(values) != len(feature_names):
            frame = pd.DataFrame(columns=["feature", "importance"])
        else:
            frame = pd.DataFrame({"feature": feature_names, "importance": values}).sort_values(
                "importance", ascending=False
            )
        path = self.output_dir / "feature_importance.csv"
        frame.to_csv(path, index=False)
        return path

    def generate_forensic_report(self, analyzed_df: pd.DataFrame) -> Path:
        label_col = "label"
        if "predicted_label" in analyzed_df.columns:
            label_col = "predicted_label"
        label_counts = analyzed_df[label_col].value_counts() if label_col in analyzed_df.columns else pd.Series(dtype=int)
        severity_col = "predicted_severity" if "predicted_severity" in analyzed_df.columns else "severity"
        severity_counts = analyzed_df[severity_col].value_counts() if severity_col in analyzed_df.columns else pd.Series(dtype=int)
        lines = [
            "# Forensic Analysis Report",
            "",
            f"- Events analyzed: {len(analyzed_df)}",
            "",
            "## Detected Label Distribution",
            "",
        ]
        lines.extend(f"- {label}: {count}" for label, count in label_counts.items())
        lines.extend(["", "## Severity Distribution", ""])
        lines.extend(f"- {severity}: {count}" for severity, count in severity_counts.items())
        lines.extend(
            [
                "",
                "## Interpretation",
                "",
                "Access log fields identify the requested resource, status code, latency, and response size. JWT fields identify whether authentication material was present, valid, expired, or role-mismatched. Sequence fields identify request order, rate, and endpoint transitions. Combining these sources supports forensic findings such as BOLA/IDOR, BFLA, JWT abuse, endpoint enumeration, and data exfiltration patterns.",
            ]
        )
        path = self.output_dir / "forensic_analysis_report.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path


class ForensicPipeline:
    def __init__(
        self,
        model_path: str | Path = "models/multiclass_classifier.pkl",
    ) -> None:
        self.model_path = Path(model_path)

    def run_dataset_analysis(self, dataset_path: str | Path = DEFAULT_DATASET_PATH, output_dir: str | Path = DEFAULT_REPORT_DIR) -> pd.DataFrame:
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        df = load_dataset(dataset_path)
        generator = ReportGenerator(output)
        generator.generate_dataset_summary(df)
        if self.model_path.exists():
            detector = AbuseDetector(self.model_path)
            analyzed = detector.analyze_dataframe(df)
            prediction_columns = [
                "timestamp",
                "request_id",
                "jwt_sub",
                "simulated_source_ip",
                "user_agent",
                "http_method",
                "endpoint_template",
                "status_code",
                "label",
                "predicted_label",
                "is_abuse",
                "risk_score",
                "predicted_severity",
                "evidence",
                "model_confidence",
                "predicted_recommended_action",
            ]
            available_columns = [col for col in prediction_columns if col in analyzed.columns]
            analyzed[available_columns].to_csv(output / "forensic_predictions.csv", index=False)
            generator.generate_forensic_report(analyzed)
            build_timeline(df, output / "forensic_timeline.csv")
            return analyzed
        generator.generate_forensic_report(df)
        build_timeline(df, output / "forensic_timeline.csv")
        return df

    def run_event_analysis(self, events: list[dict[str, Any]], output_dir: str | Path = DEFAULT_REPORT_DIR) -> pd.DataFrame:
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        detector = AbuseDetector(self.model_path)
        rows = [detector.analyze_event(event).to_dict() for event in events]
        frame = pd.DataFrame(rows)
        frame.to_csv(output / "event_analysis.csv", index=False)
        ReportGenerator(output).generate_forensic_report(frame)
        return frame


def report_from_existing_models(output_dir: str | Path = DEFAULT_REPORT_DIR, dataset_path: str | Path = DEFAULT_DATASET_PATH) -> None:
    output = Path(output_dir)
    generator = ReportGenerator(output)
    df = load_dataset(dataset_path)
    generator.generate_dataset_summary(df)
    for task, model_path in {
        "binary": Path("models/binary_classifier.pkl"),
        "multiclass": Path("models/multiclass_classifier.pkl"),
    }.items():
        if not model_path.exists():
            continue
        metrics = evaluate_saved_model(model_path, dataset_path)
        bundle = joblib.load(model_path)
        generator.generate_classification_report(task, bundle.get("best_model_name", "saved_model"), metrics, bundle)
        generator.generate_confusion_matrix(task, metrics["confusion_matrix"], metrics["labels"])
        if task == "multiclass":
            generator.generate_feature_importance(bundle)
    ForensicPipeline().run_dataset_analysis(dataset_path, output)
