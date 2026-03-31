from __future__ import annotations

from src.core.enums import Side
from src.core.models import FillEvent, Position


class Portfolio:
    def __init__(self, starting_cash: float = 100000.0) -> None:
        self.starting_cash = starting_cash
        self.cash = starting_cash
        self.positions: dict[str, Position] = {}
        self.trade_log: list[FillEvent] = []

    def apply_fill(self, fill: FillEvent) -> None:
        signed_qty = fill.quantity if fill.side == Side.BUY else -fill.quantity
        position = self.positions.get(fill.symbol, Position(symbol=fill.symbol))
        previous_qty = position.quantity
        new_qty = previous_qty + signed_qty

        if previous_qty == 0 or (previous_qty > 0 and signed_qty > 0) or (previous_qty < 0 and signed_qty < 0):
            total_cost = position.avg_price * abs(previous_qty) + fill.price * fill.quantity
            total_qty = abs(previous_qty) + fill.quantity
            position.avg_price = total_cost / total_qty if total_qty else 0.0
            position.entry_time = fill.timestamp if position.entry_time is None else position.entry_time
        else:
            closing_qty = min(abs(previous_qty), fill.quantity)
            pnl_sign = 1 if previous_qty > 0 else -1
            position.realized_pnl += pnl_sign * closing_qty * (fill.price - position.avg_price)
            if new_qty == 0:
                position.avg_price = 0.0
                position.entry_time = None

        position.quantity = new_qty
        self.positions[fill.symbol] = position
        cash_delta = fill.price * fill.quantity
        self.cash += -cash_delta if fill.side == Side.BUY else cash_delta
        self.cash -= fill.commission + fill.slippage
        self.trade_log.append(fill)

    def mark_to_market(self, prices: dict[str, float]) -> float:
        equity = self.cash
        for symbol, position in self.positions.items():
            price = prices.get(symbol, position.avg_price)
            equity += position.quantity * price
            position.unrealized_pnl = position.quantity * (price - position.avg_price)
        return equity
