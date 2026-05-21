from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from api_abuse_forensics.detector import AbuseDetector
from api_abuse_forensics.evaluator import evaluate_saved_model
from api_abuse_forensics.report import ForensicPipeline, report_from_existing_models
from api_abuse_forensics.trainer import ModelTrainer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="api-abuse", description="Local API abuse forensic framework")
    subparsers = parser.add_subparsers(dest="command", required=True)

    train_binary = subparsers.add_parser("train-binary")
    train_binary.add_argument("dataset")

    train_multiclass = subparsers.add_parser("train-multiclass")
    train_multiclass.add_argument("dataset")

    evaluate = subparsers.add_parser("evaluate")
    evaluate.add_argument("--model", required=True)
    evaluate.add_argument("--dataset", required=True)

    analyze_csv = subparsers.add_parser("analyze-csv")
    analyze_csv.add_argument("dataset")
    analyze_csv.add_argument("--model", required=True)
    analyze_csv.add_argument("--output", default="reports/forensic_predictions.csv")

    report = subparsers.add_parser("report")
    report.add_argument("--output", default="reports")
    report.add_argument("--dataset", default="dataset/labeled_api_abuse_dataset.csv")

    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "train-binary":
        result = ModelTrainer().train_binary(args.dataset)
        print(json.dumps(result.to_dict(), indent=2))
    elif args.command == "train-multiclass":
        result = ModelTrainer().train_multiclass(args.dataset)
        print(json.dumps(result.to_dict(), indent=2))
    elif args.command == "evaluate":
        metrics = evaluate_saved_model(args.model, args.dataset)
        print(metrics["classification_report"])
        print(json.dumps({k: v for k, v in metrics.items() if k not in {"classification_report", "classification_report_dict"}}, indent=2))
    elif args.command == "analyze-csv":
        df = pd.read_csv(args.dataset)
        detector = AbuseDetector(args.model)
        analyzed = detector.analyze_dataframe(df)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        analyzed.to_csv(output, index=False)
        print(f"Wrote {output}")
    elif args.command == "report":
        report_from_existing_models(args.output, args.dataset)
        print(f"Wrote reports to {args.output}")


if __name__ == "__main__":
    main()
