from __future__ import annotations

import pandas as pd


def resample_bars(df: pd.DataFrame, timeframe: str = "5min") -> pd.DataFrame:
    if df.empty:
        return df.copy()
    if "timestamp" not in df.columns:
        raise ValueError("timestamp column is required for resampling")

    source = df.copy().set_index("timestamp")
    grouped = []
    for symbol, frame in source.groupby("symbol"):
        agg = frame.resample(timeframe).agg(
            {
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
                "bid": "last",
                "ask": "last",
            }
        )
        agg["symbol"] = symbol
        agg = agg.dropna(subset=["open", "high", "low", "close"]).reset_index()
        grouped.append(agg)
    result = pd.concat(grouped, ignore_index=True) if grouped else pd.DataFrame()
    result["timeframe"] = timeframe
    return result
