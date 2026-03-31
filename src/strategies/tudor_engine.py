from __future__ import annotations

import pandas as pd

from src.core.enums import Regime, RiskState, SignalDirection
from src.core.models import StrategyOutput


class TudorEngine:
    name = "macro_regime_intraday"

    def evaluate(self, df: pd.DataFrame) -> StrategyOutput:
        row = df.iloc[-1]
        regime = Regime(row["regime"]) if row.get("regime") in {item.value for item in Regime} else Regime.UNKNOWN
        reasons: list[str] = [f"regime_{regime.value}"]
        bias = SignalDirection.FLAT
        long_score = 0.0
        short_score = 0.0
        do_not_trade = False
        risk_state = RiskState.NORMAL

        gap = float(row.get("gap", 0.0) or 0.0)
        trend_strength = float(row.get("trend_strength", 0.0) or 0.0)
        panic_score = float(row.get("panic_score", 0.0) or 0.0)
        vol = float(row.get("volatility", 0.0) or 0.0)

        if regime == Regime.PANIC:
            do_not_trade = True
            risk_state = RiskState.HALT
            reasons.append("panic_regime_block")
        elif regime == Regime.SQUEEZE:
            reasons.append("squeeze_watch_breakout")
            if trend_strength > 0:
                long_score += 0.35
            elif trend_strength < 0:
                short_score += 0.35
        elif regime == Regime.TREND:
            reasons.append("trend_follow_breakout")
            if trend_strength > 0:
                long_score += 0.5
            else:
                short_score += 0.5
        elif regime == Regime.REVERSAL:
            reasons.append("reversal_fade_bias")
            if gap > 0:
                short_score += 0.45
            else:
                long_score += 0.45
        else:
            reasons.append("choppy_reduce_risk")
            risk_state = RiskState.CAUTION
            do_not_trade = vol < 0.001

        if not do_not_trade:
            if long_score > short_score and long_score >= 0.35:
                bias = SignalDirection.LONG
            elif short_score > long_score and short_score >= 0.35:
                bias = SignalDirection.SHORT

        confidence = min(max(max(long_score, short_score) + abs(gap) * 5 - panic_score, 0.0), 0.99)
        return StrategyOutput(
            engine_name=self.name,
            timestamp=row["timestamp"],
            symbol=row["symbol"],
            regime=regime,
            bias=bias,
            long_score=round(long_score, 4),
            short_score=round(short_score, 4),
            confidence=round(confidence, 4),
            expected_holding_minutes=30,
            risk_state=risk_state,
            do_not_trade=do_not_trade,
            reason_codes=reasons,
            diagnostics={
                "gap": gap,
                "trend_strength": trend_strength,
                "panic_score": panic_score,
                "volatility": vol,
            },
        )
