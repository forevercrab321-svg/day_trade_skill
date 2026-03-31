from pathlib import Path

from src.backtest.engine import BacktestEngine


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_backtest_runs_and_returns_metrics():
    engine = BacktestEngine(PROJECT_ROOT)
    result = engine.run(PROJECT_ROOT / "data/raw/sample.csv", symbol="SPY")
    assert result.symbol == "SPY"
    assert "trade_count" in result.metrics
