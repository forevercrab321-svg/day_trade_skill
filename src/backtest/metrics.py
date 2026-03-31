from __future__ import annotations

import math

import pandas as pd

from src.core.models import TradeRecord


def compute_trade_metrics(trades: list[TradeRecord], equity_curve: list[dict]) -> dict[str, float | int | str]:
    if not trades:
        return {
            "trade_count": 0,
            "win_rate": 0.0,
            "profit_factor": 0.0,
            "expectancy": 0.0,
            "avg_hold_minutes": 0.0,
            "max_drawdown": 0.0,
        }
    pnl = [trade.net_pnl for trade in trades]
    wins = [value for value in pnl if value > 0]
    losses = [value for value in pnl if value < 0]
    expectancy = sum(pnl) / len(pnl)
    profit_factor = (sum(wins) / abs(sum(losses))) if losses else float("inf")
    hold = sum(trade.hold_minutes for trade in trades) / len(trades)
    equity_df = pd.DataFrame(equity_curve)
    if not equity_df.empty:
        equity_df["peak"] = equity_df["equity"].cummax()
        equity_df["drawdown"] = equity_df["equity"] - equity_df["peak"]
        max_drawdown = float(equity_df["drawdown"].min())
        returns = equity_df["equity"].pct_change().dropna()
        sharpe_like = float((returns.mean() / returns.std()) * math.sqrt(252)) if not returns.empty and returns.std() != 0 else 0.0
    else:
        max_drawdown = 0.0
        sharpe_like = 0.0

    return {
        "trade_count": len(trades),
        "win_rate": round(len(wins) / len(trades), 4),
        "profit_factor": round(float(profit_factor), 4) if profit_factor != float("inf") else "inf",
        "expectancy": round(float(expectancy), 4),
        "avg_hold_minutes": round(float(hold), 2),
        "max_drawdown": round(max_drawdown, 2),
        "sharpe_like": round(sharpe_like, 4),
    }
