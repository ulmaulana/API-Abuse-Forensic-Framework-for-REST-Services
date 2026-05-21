from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import analytics, cases, datasets, detection, reports, simulation

app = FastAPI(
    title="API Abuse Forensics Dashboard API",
    description="Local dashboard backend for API abuse simulation and forensic detection.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(datasets.router)
app.include_router(detection.router)
app.include_router(reports.router)
app.include_router(simulation.router)
app.include_router(analytics.router)
app.include_router(cases.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
