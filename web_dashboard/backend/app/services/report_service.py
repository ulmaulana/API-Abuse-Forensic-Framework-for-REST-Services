from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[4]
REPORT_DIR = ROOT_DIR / "reports"
ALLOWED_SUFFIXES = {".md", ".csv", ".txt", ".png"}


def list_reports() -> list[dict[str, object]]:
    if not REPORT_DIR.exists():
        return []
    reports = []
    for path in sorted(REPORT_DIR.iterdir()):
        if path.is_file() and path.suffix.lower() in ALLOWED_SUFFIXES:
            reports.append(
                {
                    "name": path.name,
                    "size_bytes": path.stat().st_size,
                    "type": path.suffix.lower().lstrip("."),
                    "image_url": f"/api/reports/assets/{path.name}" if path.suffix.lower() == ".png" else None,
                }
            )
    return reports


def read_report(name: str) -> dict[str, object]:
    safe_name = Path(name).name
    path = REPORT_DIR / safe_name
    if not path.exists() or path.suffix.lower() not in ALLOWED_SUFFIXES or path.suffix.lower() == ".png":
        raise FileNotFoundError(safe_name)
    return {
        "name": safe_name,
        "type": path.suffix.lower().lstrip("."),
        "content": path.read_text(encoding="utf-8", errors="replace"),
    }
