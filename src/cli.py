from __future__ import annotations

import json
from pathlib import Path

import typer
from rich import print
from rich.console import Console
from rich.table import Table

from src.backtest.engine import BacktestEngine
from src.backtest.reports import latest_report, write_report
from src.core.config import load_app_config
from src.data.cache import MarketCache
from src.data.loaders import DataLoader
from src.live.live_runner import LiveRunner

app = typer.Typer(help="DAY TRADE SKILL CLI")
console = Console()
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@app.command("doctor")
def doctor() -> None:
    cfg = load_app_config(PROJECT_ROOT)
    table = Table(title="DAY TRADE SKILL Doctor")
    table.add_column("Check")
    table.add_column("Value")
    table.add_row("Project Root", str(PROJECT_ROOT))
    table.add_row("Default Timezone", cfg.default.get("default_timezone", "n/a"))
    table.add_row("Execution Mode", cfg.default.get("execution", {}).get("mode", "paper"))
    table.add_row("Live Enabled", str(cfg.default.get("execution", {}).get("live_mode", False)))
    table.add_row("Cache DB", str(PROJECT_ROOT / cfg.default.get("data", {}).get("cache_db", "data/processed/market_cache.duckdb")))
    console.print(table)


@app.command("ingest-data")
def ingest_data(
    source: str = typer.Option("csv", help="Data source type."),
    path: str = typer.Option(..., help="Path to source data."),
    table_name: str = typer.Option("market_bars", help="DuckDB table name."),
    tf: str = typer.Option("1min", help="Target timeframe."),
) -> None:
    if source != "csv":
        raise typer.BadParameter("Only csv source is currently implemented")
    cfg = load_app_config(PROJECT_ROOT)
    cache = MarketCache(PROJECT_ROOT / cfg.default["data"]["cache_db"])
    loader = DataLoader(cache=cache, timezone=cfg.default.get("default_timezone", "America/New_York"))
    df = loader.ingest_csv_to_cache(path=Path(path), table_name=table_name, timeframe=tf)
    print({"rows": len(df), "table_name": table_name, "status": "ingested"})


@app.command("backtest")
def backtest(
    strategy: str = typer.Option("all", help="Strategy selection."),
    symbol: str = typer.Option(..., help="Symbol to backtest."),
    tf: str = typer.Option("1min", help="Timeframe."),
    path: str = typer.Option("data/raw/sample.csv", help="Input CSV path."),
) -> None:
    engine = BacktestEngine(PROJECT_ROOT)
    result = engine.run(PROJECT_ROOT / path, symbol=symbol, timeframe=tf, strategy=strategy)
    report_path = write_report(result, PROJECT_ROOT / "reports")
    print(result.model_dump())
    print({"report": str(report_path)})


@app.command("paper-run")
def paper_run(
    symbol: str = typer.Option(..., help="Symbol to simulate."),
    tf: str = typer.Option("1min", help="Timeframe."),
    path: str = typer.Option("data/raw/sample.csv", help="Input CSV path."),
) -> None:
    engine = BacktestEngine(PROJECT_ROOT)
    result = engine.run(PROJECT_ROOT / path, symbol=symbol, timeframe=tf, strategy="paper_run")
    latest_trade = result.trades[-1].model_dump() if result.trades else {"status": "no_trade"}
    print({"mode": "paper", "symbol": symbol, "last_trade": latest_trade, "metrics": result.metrics})


@app.command("simulate-day")
def simulate_day(
    symbol: str = typer.Option(..., help="Symbol."),
    date: str = typer.Option(..., help="Trading date."),
    path: str = typer.Option("data/raw/sample.csv", help="Input CSV path."),
    tf: str = typer.Option("1min", help="Timeframe."),
) -> None:
    engine = BacktestEngine(PROJECT_ROOT)
    result = engine.run(PROJECT_ROOT / path, symbol=symbol, timeframe=tf, strategy=f"simulate_day_{date}")
    filtered = [trade.model_dump() for trade in result.trades if trade.entry_time.strftime("%Y-%m-%d") == date]
    print({"date": date, "symbol": symbol, "trade_count": len(filtered), "trades": filtered, "metrics": result.metrics})


@app.command("report")
def report(latest: bool = typer.Option(True, "--latest", help="Show latest report.")) -> None:
    if latest:
        print(latest_report(PROJECT_ROOT / "reports"))


@app.command("live-dispatch-preview")
def live_dispatch_preview(symbol: str = typer.Option("SPY")) -> None:
    runner = LiveRunner(live_mode=False)
    payload = runner.dispatch(
        decision=engine_preview_decision(symbol)
    )
    print(payload)


def engine_preview_decision(symbol: str):
    from datetime import datetime

    from src.core.enums import ActionType, Regime, RiskState, SignalDirection
    from src.core.models import MetaDecision

    return MetaDecision(
        timestamp=datetime.utcnow(),
        symbol=symbol,
        action=ActionType.WATCHLIST,
        confidence=0.0,
        regime=Regime.UNKNOWN,
        risk_state=RiskState.NORMAL,
        paper_allowed=True,
        live_allowed=False,
        human_confirm_required=True,
        direction=SignalDirection.FLAT,
        reason_codes=["preview_only"],
        supporting_engines=[],
        payload={},
    )


if __name__ == "__main__":
    app()
