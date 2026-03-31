from __future__ import annotations

import pandas as pd

from src.core.enums import Regime, RiskState, SignalDirection
from src.core.models import StrategyOutput


class SchwartzEngine:
    name = "tactical_tape_technical"

    def evaluate(self, df: pd.DataFrame) -> StrategyOutput:
        row = df.iloc[-1]
        history = df.tail(20)
        prior_high = float(history["high"].iloc[:-1].max()) if len(history) > 1 else float(row["high"])
        prior_low = float(history["low"].iloc[:-1].min()) if len(history) > 1 else float(row["low"])
        close = float(row["close"])
        vwap = float(row["vwap"])
        direction = SignalDirection.FLAT
        reasons: list[str] = []
        setup = None
        entry_zone = None
        stop_zone = None
        take_profit_zone = None
        long_score = 0.0
        short_score = 0.0

        if close > prior_high and close > vwap and row["volume_z"] > 0.5:
            setup = "ORB_BREAKOUT"
            direction = SignalDirection.LONG
            long_score = 0.62
            entry_zone = (close * 0.999, close * 1.001)
            stop_zone = (vwap * 0.998, vwap)
            take_profit_zone = (close * 1.003, close * 1.008)
            reasons.extend(["opening_range_breakout", "vwap_above", "volume_confirmed"])
        elif close < prior_low and close < vwap and row["volume_z"] > 0.5:
            setup = "ORB_BREAKDOWN"
            direction = SignalDirection.SHORT
            short_score = 0.62
            entry_zone = (close * 0.999, close * 1.001)
            stop_zone = (vwap, vwap * 1.002)
            take_profit_zone = (close * 0.992, close * 0.997)
            reasons.extend(["opening_range_breakdown", "vwap_below", "volume_confirmed"])
        elif close > vwap and row["bar_imbalance"] > 0.2:
            setup = "VWAP_RECLAIM"
            direction = SignalDirection.LONG
            long_score = 0.48
            entry_zone = (vwap, close)
            stop_zone = (vwap * 0.997, vwap * 0.999)
            take_profit_zone = (close * 1.002, close * 1.006)
            reasons.extend(["vwap_reclaim", "buy_imbalance"])
        elif close < vwap and row["bar_imbalance"] < -0.2:
            setup = "VWAP_REJECT"
            direction = SignalDirection.SHORT
            short_score = 0.48
            entry_zone = (close, vwap)
            stop_zone = (vwap * 1.001, vwap * 1.003)
            take_profit_zone = (close * 0.994, close * 0.998)
            reasons.extend(["vwap_reject", "sell_imbalance"])
        else:
            reasons.append("no_clean_tactical_setup")

        return StrategyOutput(
            engine_name=self.name,
            timestamp=row["timestamp"],
            symbol=row["symbol"],
            regime=Regime.UNKNOWN,
            bias=direction,
            long_score=long_score,
            short_score=short_score,
            confidence=max(long_score, short_score),
            expected_holding_minutes=15,
            setup_name=setup,
            entry_zone=entry_zone,
            stop_zone=stop_zone,
            take_profit_zone=take_profit_zone,
            risk_state=RiskState.NORMAL,
            reason_codes=reasons,
            diagnostics={
                "prior_high": prior_high,
                "prior_low": prior_low,
                "vwap": vwap,
            },
        )
