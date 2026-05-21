from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class DetectionResult:
    is_abuse: bool
    label: str
    risk_score: float
    severity: str
    evidence: list[str] = field(default_factory=list)
    recommended_action: str = "Continue monitoring."
    model_confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class TrainingResult:
    task: str
    model_name: str
    model_path: str
    accuracy: float
    weighted_precision: float
    weighted_recall: float
    weighted_f1: float
    labels: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
