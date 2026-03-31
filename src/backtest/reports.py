from __future__ import annotations

import json
from pathlib import Path

from src.core.models import BacktestResult
from src.core.utils import ensure_dir


def write_report(result: BacktestResult, report_dir: str | Path = "reports") -> Path:
    target_dir = ensure_dir(report_dir)
    filename = f"backtest_{result.symbol}_{result.start.strftime('%Y%m%d_%H%M%S')}.json"
    path = target_dir / filename
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


def latest_report(report_dir: str | Path = "reports") -> dict:
    files = sorted(Path(report_dir).glob("backtest_*.json"))
    if not files:
        return {"status": "missing", "message": "No backtest reports found."}
    return json.loads(files[-1].read_text(encoding="utf-8"))
