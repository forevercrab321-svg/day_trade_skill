from __future__ import annotations

import pandas as pd

from src.data.schema import OPTIONAL_COLUMNS, REQUIRED_COLUMNS


def standardize_bars(df: pd.DataFrame, timezone: str = "America/New_York") -> pd.DataFrame:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    clean = df.copy()
    clean.columns = [col.lower() for col in clean.columns]
    clean["timestamp"] = pd.to_datetime(clean["timestamp"], utc=True).dt.tz_convert(timezone)
    clean = clean.sort_values(["symbol", "timestamp"]).drop_duplicates(["symbol", "timestamp"])

    numeric_columns = [c for c in REQUIRED_COLUMNS if c not in {"timestamp", "symbol"}] + [c for c in OPTIONAL_COLUMNS if c in clean.columns and c not in {"timeframe", "venue"}]
    for column in numeric_columns:
        clean[column] = pd.to_numeric(clean[column], errors="coerce")

    clean["volume"] = clean["volume"].fillna(0)
    clean[["open", "high", "low", "close"]] = clean[["open", "high", "low", "close"]].ffill().bfill()
    if "bid" in clean.columns and "ask" in clean.columns:
        clean["bid"] = clean["bid"].fillna(clean["close"])
        clean["ask"] = clean["ask"].fillna(clean["close"])
    clean["timeframe"] = clean.get("timeframe", "1min")
    return clean
