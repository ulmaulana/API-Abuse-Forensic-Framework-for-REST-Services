from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DetectEventRequest(BaseModel):
    event: dict[str, Any] = Field(default_factory=dict)


class SimulationRunRequest(BaseModel):
    scenario: str = "normal"
    overrides: dict[str, Any] = Field(default_factory=dict)


class BatchDetectRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(default_factory=list)
    limit: int = 250

