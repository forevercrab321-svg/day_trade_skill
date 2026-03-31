from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.core.utils import ensure_dir


class MarketCache:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        ensure_dir(self.db_path.parent)

    def write_bars(self, table_name: str, df: pd.DataFrame) -> None:
        with duckdb.connect(str(self.db_path)) as conn:
            conn.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM df")

    def read_bars(self, table_name: str) -> pd.DataFrame:
        with duckdb.connect(str(self.db_path)) as conn:
            return conn.execute(f"SELECT * FROM {table_name} ORDER BY timestamp").df()

    def list_tables(self) -> list[str]:
        with duckdb.connect(str(self.db_path)) as conn:
            rows = conn.execute("SHOW TABLES").fetchall()
        return [row[0] for row in rows]
