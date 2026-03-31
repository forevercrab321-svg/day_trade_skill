from pathlib import Path

from src.backtest.engine import BacktestEngine
from src.strategies.meta_engine import MetaDecisionEngine
from src.strategies.schwartz_engine import SchwartzEngine
from src.strategies.simons_engine import SimonsEngine
from src.strategies.tudor_engine import TudorEngine


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_strategy_outputs_are_structured():
    engine = BacktestEngine(PROJECT_ROOT)
    frame = engine.prepare_data(PROJECT_ROOT / "data/raw/sample.csv")
    window = frame.iloc[:25]
    outputs = [SimonsEngine().evaluate(window), TudorEngine().evaluate(window), SchwartzEngine().evaluate(window)]
    decision = MetaDecisionEngine().decide(symbol="SPY", outputs=outputs, live_mode=False)
    assert decision.symbol == "SPY"
    assert decision.action.value in {"NO_TRADE", "WATCHLIST", "PAPER_LONG", "PAPER_SHORT", "LIVE_LONG_CONFIRM", "LIVE_SHORT_CONFIRM"}
