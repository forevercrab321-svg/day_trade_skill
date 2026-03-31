from __future__ import annotations

from math import floor


def size_by_risk(account_equity: float, risk_per_trade_pct: float, entry_price: float, stop_price: float, max_notional_pct: float) -> tuple[int, float]:
    risk_amount = account_equity * risk_per_trade_pct
    per_share_risk = abs(entry_price - stop_price)
    if per_share_risk <= 0:
        return 0, risk_amount
    qty_by_risk = floor(risk_amount / per_share_risk)
    qty_by_notional = floor((account_equity * max_notional_pct) / entry_price)
    return max(min(qty_by_risk, qty_by_notional), 0), risk_amount
