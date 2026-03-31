from __future__ import annotations

import pandas as pd

from src.core.utils import rolling_zscore


def compute_microstructure_features(df: pd.DataFrame) -> pd.DataFrame:
    frame = df.copy().sort_values("timestamp")
    body = (frame["close"] - frame["open"]).abs()
    candle_range = (frame["high"] - frame["low"]).replace(0, pd.NA)
    upper_wick = frame["high"] - frame[["open", "close"]].max(axis=1)
    lower_wick = frame[["open", "close"]].min(axis=1) - frame["low"]
    frame["wick_body_ratio"] = ((upper_wick + lower_wick) / body.replace(0, pd.NA)).fillna(0.0)
    frame["bar_imbalance"] = ((frame["close"] - frame["open"]) / candle_range).fillna(0.0)
    frame["return_autocorr_proxy"] = frame["close"].pct_change().rolling(5).corr(frame["close"].pct_change().shift(1)).fillna(0.0)
    frame["volume_burst"] = rolling_zscore(frame["volume"], 10)
    frame["spread_bps"] = (((frame.get("ask", frame["close"]) - frame.get("bid", frame["close"])) / frame["close"]) * 10000).fillna(0.0)
    return frame
