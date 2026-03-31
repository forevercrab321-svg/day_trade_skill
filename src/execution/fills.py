from __future__ import annotations

from src.core.models import FillEvent


def fill_cost(fill: FillEvent) -> float:
    gross = fill.quantity * fill.price
    return gross + fill.commission + fill.slippage
