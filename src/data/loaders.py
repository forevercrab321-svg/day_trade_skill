from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.cache import MarketCache
from src.data.cleaners import standardize_bars
from src.data.resampler import resample_bars


class DataLoader:
    def __init__(self, cache: MarketCache | None = None, timezone: str = "America/New_York") -> None:
        self.cache = cache
        self.timezone = timezone

    def load_csv(self, path: str | Path, timeframe: str | None = None) -> pd.DataFrame:
        df = pd.read_csv(path)
        clean = standardize_bars(df, timezone=self.timezone)
        if timeframe and timeframe != str(clean["timeframe"].iloc[0]):
            clean = resample_bars(clean, timeframe=timeframe)
        return clean

    def ingest_csv_to_cache(self, path: str | Path, table_name: str, timeframe: str | None = None) -> pd.DataFrame:
        df = self.load_csv(path=path, timeframe=timeframe)
        if not self.cache:
            raise ValueError("Cache is not configured")
        self.cache.write_bars(table_name, df)
        return df

    def load_from_cache(self, table_name: str) -> pd.DataFrame:
        if not self.cache:
            raise ValueError("Cache is not configured")
        return self.cache.read_bars(table_name)
