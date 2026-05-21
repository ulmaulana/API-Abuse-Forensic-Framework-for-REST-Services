from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from api_abuse_forensics.config import DEFAULT_MODEL_DIR, DEFAULT_REPORT_DIR
from api_abuse_forensics.data_loader import load_dataset
from api_abuse_forensics.feature_builder import normalize_dataframe
from api_abuse_forensics.preprocessing import build_preprocessor, prepare_model_input, select_feature_columns
from api_abuse_forensics.report import ReportGenerator
from api_abuse_forensics.types import TrainingResult
from api_abuse_forensics.xgb_model import XGBoostLabelClassifier


class ModelTrainer:
    def __init__(
        self,
        model_dir: str | Path = DEFAULT_MODEL_DIR,
        report_dir: str | Path = DEFAULT_REPORT_DIR,
        random_state: int = 42,
        models_to_train: tuple[str, ...] | None = None,
    ) -> None:
        self.model_dir = Path(model_dir)
        self.report_dir = Path(report_dir)
        self.random_state = random_state
        self.models_to_train = models_to_train
        self.last_bundle: dict[str, Any] | None = None
        self.last_result: TrainingResult | None = None

    def train_binary(self, dataset_path: str | Path) -> TrainingResult:
        return self._train(dataset_path, task="binary", output_name="binary_classifier.pkl")

    def train_multiclass(self, dataset_path: str | Path) -> TrainingResult:
        return self._train(dataset_path, task="multiclass", output_name="multiclass_classifier.pkl")

    def evaluate(self) -> dict[str, Any]:
        if not self.last_bundle:
            raise RuntimeError("No model has been trained in this ModelTrainer instance.")
        return self.last_bundle["evaluation"]

    def save_model(self, path: str | Path) -> None:
        if not self.last_bundle:
            raise RuntimeError("No model has been trained in this ModelTrainer instance.")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.last_bundle, path)

    def _train(self, dataset_path: str | Path, task: str, output_name: str) -> TrainingResult:
        df = normalize_dataframe(load_dataset(dataset_path))
        numeric_features, categorical_features = select_feature_columns(df)
        X = prepare_model_input(df, numeric_features, categorical_features)
        y = df["label"].map(lambda value: "normal" if value == "normal" else "abnormal") if task == "binary" else df["label"]

        stratify = y if y.value_counts().min() >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.25,
            random_state=self.random_state,
            stratify=stratify,
        )

        results = []
        for name, estimator in self._candidate_estimators().items():
            if self.models_to_train and name not in self.models_to_train:
                continue
            pipeline = Pipeline(
                steps=[
                    ("preprocessor", build_preprocessor(numeric_features, categorical_features)),
                    ("classifier", estimator),
                ]
            )
            pipeline.fit(X_train, y_train)
            metrics = self._metrics(pipeline, X_test, y_test)
            results.append((name, pipeline, metrics))

        if not results:
            raise RuntimeError("No candidate models were selected for training.")

        best_name, best_model, best_metrics = sorted(
            results,
            key=lambda item: (item[2]["weighted_f1"], item[2]["weighted_recall"]),
            reverse=True,
        )[0]

        labels = sorted(pd.Series(y).unique().tolist())
        bundle = {
            "model": best_model,
            "task": task,
            "best_model_name": best_name,
            "candidate_metrics": {name: metrics for name, _, metrics in results},
            "numeric_features": numeric_features,
            "categorical_features": categorical_features,
            "feature_columns": numeric_features + categorical_features,
            "labels": labels,
            "evaluation": best_metrics,
            "dataset_path": str(dataset_path),
        }

        self.model_dir.mkdir(parents=True, exist_ok=True)
        model_path = self.model_dir / output_name
        joblib.dump(bundle, model_path)
        self.last_bundle = bundle

        report_generator = ReportGenerator(self.report_dir)
        report_generator.generate_classification_report(task, best_name, best_metrics, bundle)
        report_generator.generate_confusion_matrix(task, best_metrics["confusion_matrix"], labels)
        if task == "multiclass":
            report_generator.generate_feature_importance(bundle)
        report_generator.generate_dataset_summary(df)

        result = TrainingResult(
            task=task,
            model_name=best_name,
            model_path=str(model_path),
            accuracy=best_metrics["accuracy"],
            weighted_precision=best_metrics["weighted_precision"],
            weighted_recall=best_metrics["weighted_recall"],
            weighted_f1=best_metrics["weighted_f1"],
            labels=labels,
        )
        self.last_result = result
        return result

    def _candidate_estimators(self) -> dict[str, Any]:
        return {
            "xgboost": XGBoostLabelClassifier(
                n_estimators=120,
                max_depth=5,
                learning_rate=0.08,
                subsample=0.9,
                colsample_bytree=0.9,
                random_state=self.random_state,
                n_jobs=-1,
            ),
        }

    def _metrics(self, model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict[str, Any]:
        y_pred = model.predict(X_test)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test,
            y_pred,
            average="weighted",
            zero_division=0,
        )
        labels = sorted(pd.Series(y_test).unique().tolist())
        return {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "weighted_precision": float(precision),
            "weighted_recall": float(recall),
            "weighted_f1": float(f1),
            "classification_report": classification_report(y_test, y_pred, zero_division=0),
            "classification_report_dict": classification_report(y_test, y_pred, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y_test, y_pred, labels=labels).tolist(),
            "labels": labels,
        }
