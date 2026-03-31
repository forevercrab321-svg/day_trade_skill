from __future__ import annotations

from collections import deque


class SignalBus:
    def __init__(self, maxlen: int = 1000) -> None:
        self.queue = deque(maxlen=maxlen)

    def publish(self, payload: dict) -> None:
        self.queue.append(payload)

    def drain(self) -> list[dict]:
        items = list(self.queue)
        self.queue.clear()
        return items
