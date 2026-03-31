from pathlib import Path

from src.backtest.engine import BacktestEngine


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_feature_pipeline_columns_exist():
    engine = BacktestEngine(PROJECT_ROOT)
    frame = engine.prepare_data(PROJECT_ROOT / "data/raw/sample.csv")
    for column in ["vwap", "vwap_dev_z", "volume_z", "bar_imbalance", "regime"]:
        assert column in frame.columns
