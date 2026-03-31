from __future__ import annotations

import numpy as np
import pandas as pd

from src.core.utils import rolling_zscore, safe_divide


def compute_intraday_features(df: pd.DataFrame, benchmark_df: pd.DataFrame | None = None) -> pd.DataFrame:
    frame = df.copy().sort_values("timestamp")
    typical_price = (frame["high"] + frame["low"] + frame["close"]) / 3
    cumulative_vol = frame["volume"].cumsum().replace(0, np.nan)
    frame["vwap"] = (typical_price * frame["volume"]).cumsum() / cumulative_vol
    frame["return_1"] = frame["close"].pct_change().fillna(0.0)
    frame["return_3"] = frame["close"].pct_change(3).fillna(0.0)
    frame["return_5"] = frame["close"].pct_change(5).fillna(0.0)
    frame["vwap_dev"] = safe_divide(1.0, 1.0) * ((frame["close"] - frame["vwap"]) / frame["vwap"]).fillna(0.0)
    frame["vwap_dev_z"] = rolling_zscore(frame["vwap_dev"], 20)
    frame["volume_z"] = rolling_zscore(frame["volume"], 20)
    frame["range"] = frame["high"] - frame["low"]
    frame["volatility"] = frame["return_1"].rolling(20).std(ddof=0).fillna(0.0)
    frame["vol_compression"] = safe_divide(1.0, 1.0) * (frame["volatility"] / frame["volatility"].rolling(20).mean().replace(0, np.nan)).fillna(0.0)
    frame["open_range_high"] = frame["high"].rolling(15, min_periods=1).max()
    frame["open_range_low"] = frame["low"].rolling(15, min_periods=1).min()
    if benchmark_df is not None and not benchmark_df.empty:
        benchmark = benchmark_df[["timestamp", "close"]].rename(columns={"close": "benchmark_close"})
        benchmark["benchmark_return_5"] = benchmark["benchmark_close"].pct_change(5).fillna(0.0)
        frame = frame.merge(benchmark[["timestamp", "benchmark_return_5"]], on="timestamp", how="left")
        frame["relative_strength"] = frame["return_5"] - frame["benchmark_return_5"].fillna(0.0)
    else:
        frame["relative_strength"] = frame["return_5"]
    return frame
