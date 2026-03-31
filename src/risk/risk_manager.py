from __future__ import annotations

from dataclasses import dataclass, field

from src.core.enums import RiskState
from src.core.models import MetaDecision, RiskDecision
from src.risk.kill_switch import KillSwitch
from src.risk.position_sizer import size_by_risk


@dataclass
class RiskLedger:
    starting_equity: float
    current_equity: float
    realized_pnl: float = 0.0
    consecutive_losses: int = 0
    open_positions: int = 0
    day_loss: float = 0.0
    events: list[str] = field(default_factory=list)


class RiskManager:
    def __init__(
        self,
        risk_cfg: dict,
        kill_switch: KillSwitch | None = None,
    ) -> None:
        self.cfg = risk_cfg.get("risk", risk_cfg)
        self.kill_switch = kill_switch or KillSwitch(bool(self.cfg.get("kill_switch", False)))

    def evaluate(
        self,
        decision: MetaDecision,
        ledger: RiskLedger,
        entry_price: float,
        stop_price: float,
        avg_volume: float,
        spread_bps: float,
    ) -> RiskDecision:
        reasons: list[str] = []
        if self.kill_switch.active:
            reasons.append(self.kill_switch.reason or "kill_switch_active")
            return RiskDecision(
                approved=False,
                risk_state=RiskState.HALT,
                max_size=0,
                risk_amount=0.0,
                kill_switch_active=True,
                reason_codes=reasons,
            )

        daily_max_loss = ledger.starting_equity * float(self.cfg.get("daily_max_loss_pct", 0.02))
        if abs(ledger.day_loss) >= daily_max_loss:
            reasons.append("daily_max_loss_hit")
        if ledger.consecutive_losses >= int(self.cfg.get("max_consecutive_losses", 3)):
            reasons.append("consecutive_loss_halt")
        if ledger.open_positions >= int(self.cfg.get("max_open_positions", 3)):
            reasons.append("max_open_positions_hit")
        if avg_volume < float(self.cfg.get("min_avg_volume", 100000)):
            reasons.append("liquidity_filter_fail")
        if spread_bps > float(self.cfg.get("max_spread_bps", 20)):
            reasons.append("spread_filter_fail")
        if decision.action.value in {"NO_TRADE", "WATCHLIST"}:
            reasons.append("meta_not_actionable")

        approved = not reasons
        size, risk_amount = size_by_risk(
            account_equity=ledger.current_equity,
            risk_per_trade_pct=float(self.cfg.get("risk_per_trade_pct", 0.005)),
            entry_price=entry_price,
            stop_price=stop_price,
            max_notional_pct=float(self.cfg.get("max_position_notional_pct", 0.2)),
        )
        risk_state = RiskState.NORMAL if approved else RiskState.CAUTION
        return RiskDecision(
            approved=approved and size > 0,
            risk_state=risk_state if approved else RiskState.HALT if "daily_max_loss_hit" in reasons else RiskState.CAUTION,
            max_size=size,
            risk_amount=risk_amount,
            stop_price=stop_price,
            kill_switch_active=self.kill_switch.active,
            reason_codes=reasons,
        )
