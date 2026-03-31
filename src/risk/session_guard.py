from __future__ import annotations

from datetime import datetime

from src.core.clock import MarketClock
from src.core.models import SessionState


class SessionGuard:
    def __init__(self, market_clock: MarketClock, no_trade_first_n_minutes: int = 5, flatten_minutes_before_close: int = 10) -> None:
        self.market_clock = market_clock
        self.no_trade_first_n_minutes = no_trade_first_n_minutes
        self.flatten_minutes_before_close = flatten_minutes_before_close

    def state(self, ts: datetime) -> SessionState:
        session = self.market_clock.session_state(ts)
        if 0 <= session.minutes_from_open < self.no_trade_first_n_minutes:
            session.do_not_trade = True
            session.notes.append("opening_cooldown")
        if session.minutes_to_close <= self.flatten_minutes_before_close:
            session.notes.append("flatten_window")
        return session
