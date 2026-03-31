from __future__ import annotations

import numpy as np
import pandas as pd

from src.core.enums import Regime


def classify_regime(df: pd.DataFrame) -> pd.DataFrame:
    frame = df.copy().sort_values("timestamp")
    frame["ema_fast"] = frame["close"].ewm(span=8, adjust=False).mean()
    frame["ema_slow"] = frame["close"].ewm(span=21, adjust=False).mean()
    frame["trend_strength"] = ((frame["ema_fast"] - frame["ema_slow"]) / frame["close"]).fillna(0.0)
    frame["atr_proxy"] = (frame["high"] - frame["low"]).rolling(14).mean().bfill().fillna(0.0)
    frame["range_ratio"] = (frame["high"] - frame["low"]) / frame["atr_proxy"].replace(0, np.nan)
    frame["gap"] = frame["open"] / frame["close"].shift(1) - 1
    frame["panic_score"] = ((frame["return_1"] if "return_1" in frame else frame["close"].pct_change().fillna(0.0)).abs() * frame["volume"].pct_change().fillna(0.0).abs()).fillna(0.0)

    regime = []
    for _, row in frame.iterrows():
        if abs(row["gap"]) > 0.01 and row["panic_score"] > 0.02:
            regime.append(Regime.PANIC.value)
        elif row["trend_strength"] > 0.002 and row["range_ratio"] > 1.0:
            regime.append(Regime.TREND.value)
        elif row["trend_strength"] < -0.002 and row["range_ratio"] > 1.0:
            regime.append(Regime.REVERSAL.value)
        elif row["range_ratio"] < 0.8:
            regime.append(Regime.SQUEEZE.value)
        else:
            regime.append(Regime.CHOPPY.value)
    frame["regime"] = regime
    return frame
