from __future__ import annotations

from src.core.models import FillEvent, OrderIntent
from src.execution.broker_base import BrokerBase


class OrderManager:
    def __init__(self, broker: BrokerBase) -> None:
        self.broker = broker
        self.orders: dict[str, OrderIntent] = {}

    def submit(self, intent: OrderIntent) -> FillEvent | None:
        fill = self.broker.submit_order(intent)
        if fill is not None:
            self.orders[fill.order_id] = intent
        return fill

    def cancel(self, order_id: str) -> bool:
        return self.broker.cancel_order(order_id)
