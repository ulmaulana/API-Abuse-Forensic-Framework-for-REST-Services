from __future__ import annotations

from fastapi import APIRouter

from app.schemas import SimulationRunRequest
from app.services.detector_service import analyze_event_with_context
from app.services.live_event_service import clear_live_events, list_live_events, save_live_event
from app.services.simulator_service import SCENARIOS, scenario_event

router = APIRouter(prefix="/api/simulation", tags=["simulation"])


@router.get("/scenarios")
def list_scenarios() -> dict[str, object]:
    return {
        "scenarios": SCENARIOS,
        "templates": {scenario: scenario_event(scenario) for scenario in SCENARIOS},
    }


@router.post("/run")
def run_simulation(payload: SimulationRunRequest) -> dict[str, object]:
    event = scenario_event(payload.scenario, payload.overrides)
    result, correlated_event = analyze_event_with_context(event)
    save_live_event(payload.scenario, correlated_event, result)
    return {"scenario": payload.scenario, "event": correlated_event, "result": result}


@router.get("/live")
def live_simulation() -> dict[str, object]:
    return {"events": list_live_events()}


@router.delete("/live")
def reset_live_simulation() -> dict[str, object]:
    clear_live_events()
    return {"events": []}
