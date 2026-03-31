from __future__ import annotations

from abc import ABC, abstractmethod

from src.core.models import FillEvent, OrderIntent, Position


class BrokerBase(ABC):
    @abstractmethod
    def submit_order(self, intent: OrderIntent) -> FillEvent | None:
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_positions(self) -> dict[str, Position]:
        raise NotImplementedError

    @abstractmethod
    def flatten_all(self) -> list[FillEvent]:
        raise NotImplementedError
