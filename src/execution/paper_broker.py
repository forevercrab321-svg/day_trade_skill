from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from src.core.enums import OrderStatus, OrderType, Side
from src.core.models import FillEvent, OrderIntent, Position
from src.execution.broker_base import BrokerBase
from src.execution.portfolio import Portfolio


class PaperBroker(BrokerBase):
    def __init__(self, starting_cash: float = 100000.0, slippage_bps: float = 1.5, commission_per_share: float = 0.003, min_commission: float = 1.0) -> None:
        self.portfolio = Portfolio(starting_cash=starting_cash)
        self.slippage_bps = slippage_bps
        self.commission_per_share = commission_per_share
        self.min_commission = min_commission
        self.cancelled_orders: set[str] = set()

    def _fill_price(self, intent: OrderIntent) -> float:
        reference = intent.limit_price or intent.stop_price or 0.0
        if reference <= 0:
            raise ValueError("Order intent requires a reference price for paper fills")
        slip = reference * self.slippage_bps / 10000
        return reference + slip if intent.side == Side.BUY else reference - slip

    def submit_order(self, intent: OrderIntent) -> FillEvent | None:
        if intent.order_type not in {OrderType.MARKET, OrderType.LIMIT, OrderType.BRACKET, OrderType.STOP, OrderType.STOP_LIMIT}:
            return None
        fill_price = self._fill_price(intent)
        commission = max(self.min_commission, intent.quantity * self.commission_per_share)
        fill = FillEvent(
            timestamp=intent.timestamp if isinstance(intent.timestamp, datetime) else datetime.utcnow(),
            order_id=str(uuid4()),
            symbol=intent.symbol,
            side=intent.side,
            quantity=intent.quantity,
            price=fill_price,
            commission=commission,
            slippage=abs(fill_price - (intent.limit_price or intent.stop_price or fill_price)) * intent.quantity,
            status=OrderStatus.FILLED,
        )
        self.portfolio.apply_fill(fill)
        return fill

    def cancel_order(self, order_id: str) -> bool:
        self.cancelled_orders.add(order_id)
        return True

    def get_positions(self) -> dict[str, Position]:
        return self.portfolio.positions

    def flatten_all(self) -> list[FillEvent]:
        fills: list[FillEvent] = []
        now = datetime.utcnow()
        for symbol, position in list(self.portfolio.positions.items()):
            if position.quantity == 0:
                continue
            side = Side.SELL if position.quantity > 0 else Side.BUY
            intent = OrderIntent(
                timestamp=now,
                symbol=symbol,
                side=side,
                order_type=OrderType.MARKET,
                quantity=abs(position.quantity),
                limit_price=position.avg_price,
                paper=True,
                human_confirm_required=False,
                reason_codes=["session_end_flatten"],
            )
            fills.append(self.submit_order(intent))
        return [fill for fill in fills if fill is not None]
