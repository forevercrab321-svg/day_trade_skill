from datetime import UTC, datetime

from src.core.enums import ActionType, Regime, RiskState, SignalDirection
from src.core.models import MetaDecision
from src.risk.risk_manager import RiskLedger, RiskManager


def test_risk_manager_blocks_on_daily_loss():
    manager = RiskManager({"risk": {"daily_max_loss_pct": 0.02, "risk_per_trade_pct": 0.005, "max_position_notional_pct": 0.2, "max_consecutive_losses": 3, "max_open_positions": 3, "min_avg_volume": 100000, "max_spread_bps": 20, "kill_switch": False}})
    decision = MetaDecision(
        timestamp=datetime.now(UTC),
        symbol="SPY",
        action=ActionType.PAPER_LONG,
        confidence=0.8,
        regime=Regime.TREND,
        risk_state=RiskState.NORMAL,
        paper_allowed=True,
        live_allowed=False,
        human_confirm_required=True,
        direction=SignalDirection.LONG,
    )
    ledger = RiskLedger(starting_equity=100000, current_equity=97000, day_loss=-2500)
    risk = manager.evaluate(decision, ledger, entry_price=100, stop_price=99, avg_volume=200000, spread_bps=5)
    assert risk.approved is False
