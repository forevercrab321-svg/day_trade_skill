from __future__ import annotations

from src.execution.broker_base import BrokerBase


class BinanceAdapter(BrokerBase):
    def submit_order(self, intent):
        raise NotImplementedError("Binance adapter is a placeholder. Enable only after adding authenticated API integration and approval controls.")

    def cancel_order(self, order_id: str) -> bool:
        raise NotImplementedError

    def get_positions(self):
        raise NotImplementedError

    def flatten_all(self):
        raise NotImplementedError
