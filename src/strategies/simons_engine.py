from __future__ import annotations

import pandas as pd

from src.core.enums import Regime, RiskState, SignalDirection
from src.core.models import StrategyOutput


class SimonsEngine:
    name = "statistical_intraday"

    def evaluate(self, df: pd.DataFrame) -> StrategyOutput:
        row = df.iloc[-1]
        long_score = 0.0
        short_score = 0.0
        reasons: list[str] = []

        if row["vwap_dev_z"] < -1.0:
            long_score += 0.25
            reasons.append("vwap_mean_reversion_long")
        if row["vwap_dev_z"] > 1.0:
            short_score += 0.25
            reasons.append("vwap_mean_reversion_short")
        if row["volume_z"] > 1.0:
            long_score += 0.15 if row["return_1"] > 0 else 0.0
            short_score += 0.15 if row["return_1"] < 0 else 0.0
            reasons.append("volume_anomaly")
        if row["relative_strength"] > 0.002:
            long_score += 0.15
            reasons.append("relative_strength_positive")
        if row["relative_strength"] < -0.002:
            short_score += 0.15
            reasons.append("relative_strength_negative")
        if row["bar_imbalance"] > 0.3 and row["return_autocorr_proxy"] > 0:
            long_score += 0.15
            reasons.append("microstructure_buy_pressure")
        if row["bar_imbalance"] < -0.3 and row["return_autocorr_proxy"] < 0:
            short_score += 0.15
            reasons.append("microstructure_sell_pressure")
        if row["vol_compression"] < 0.85:
            reasons.append("volatility_compression")
        if row["vol_compression"] > 1.15:
            reasons.append("volatility_expansion")

        direction = SignalDirection.FLAT
        if long_score > short_score and long_score >= 0.35:
            direction = SignalDirection.LONG
        elif short_score > long_score and short_score >= 0.35:
            direction = SignalDirection.SHORT

        confidence = min(max(abs(long_score - short_score) + max(long_score, short_score), 0.0), 0.99)
        return StrategyOutput(
            engine_name=self.name,
            timestamp=row["timestamp"],
            symbol=row["symbol"],
            regime=Regime.UNKNOWN,
            bias=direction,
            long_score=round(long_score, 4),
            short_score=round(short_score, 4),
            confidence=round(confidence, 4),
            expected_holding_minutes=20,
            risk_state=RiskState.NORMAL,
            reason_codes=reasons,
            diagnostics={
                "vwap_dev_z": float(row["vwap_dev_z"]),
                "volume_z": float(row["volume_z"]),
                "relative_strength": float(row["relative_strength"]),
                "bar_imbalance": float(row["bar_imbalance"]),
            },
        )
