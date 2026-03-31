from __future__ import annotations

from src.core.enums import ActionType, RiskState, SignalDirection
from src.core.models import MetaDecision, StrategyOutput
from src.core.utils import flatten_reasons


class MetaDecisionEngine:
    def decide(self, symbol: str, outputs: list[StrategyOutput], live_mode: bool = False, human_confirm_required: bool = True) -> MetaDecision:
        if not outputs:
            raise ValueError("Strategy outputs are required")
        ts = max(output.timestamp for output in outputs)
        do_not_trade = any(output.do_not_trade for output in outputs)
        reasons = flatten_reasons(output.reason_codes for output in outputs)
        supporting = [output.engine_name for output in outputs if output.bias != SignalDirection.FLAT]
        regime = next((output.regime for output in outputs if output.regime.value != "unknown"), outputs[0].regime)
        risk_state = RiskState.NORMAL
        if any(output.risk_state == RiskState.HALT for output in outputs):
            risk_state = RiskState.HALT
        elif any(output.risk_state == RiskState.DEFENSIVE for output in outputs):
            risk_state = RiskState.DEFENSIVE
        elif any(output.risk_state == RiskState.CAUTION for output in outputs):
            risk_state = RiskState.CAUTION

        long_votes = sum(1 for output in outputs if output.bias == SignalDirection.LONG)
        short_votes = sum(1 for output in outputs if output.bias == SignalDirection.SHORT)
        confidence = round(sum(output.confidence for output in outputs) / len(outputs), 4)

        action = ActionType.NO_TRADE
        direction = SignalDirection.FLAT
        if do_not_trade or risk_state == RiskState.HALT:
            reasons.append("meta_gating_block")
        elif long_votes == 0 and short_votes == 0:
            action = ActionType.WATCHLIST
            reasons.append("no_consensus_signal")
        elif long_votes > short_votes:
            direction = SignalDirection.LONG
            action = ActionType.LIVE_LONG_CONFIRM if live_mode else ActionType.PAPER_LONG
        elif short_votes > long_votes:
            direction = SignalDirection.SHORT
            action = ActionType.LIVE_SHORT_CONFIRM if live_mode else ActionType.PAPER_SHORT
        else:
            action = ActionType.WATCHLIST
            reasons.append("signal_conflict")

        if live_mode and action in {ActionType.LIVE_LONG_CONFIRM, ActionType.LIVE_SHORT_CONFIRM}:
            reasons.append("human_confirmation_required")

        return MetaDecision(
            timestamp=ts,
            symbol=symbol,
            action=action,
            confidence=confidence,
            regime=regime,
            risk_state=risk_state,
            paper_allowed=True,
            live_allowed=live_mode,
            human_confirm_required=human_confirm_required,
            direction=direction,
            reason_codes=reasons,
            supporting_engines=supporting,
            payload={
                "engine_count": len(outputs),
                "long_votes": long_votes,
                "short_votes": short_votes,
            },
        )
