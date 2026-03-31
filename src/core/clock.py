from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from src.core.enums import SessionPhase
from src.core.models import SessionState


class MarketClock:
    def __init__(self, timezone: str = "America/New_York", market_open: str = "09:30", market_close: str = "16:00") -> None:
        self.tz = ZoneInfo(timezone)
        open_hour, open_minute = map(int, market_open.split(":"))
        close_hour, close_minute = map(int, market_close.split(":"))
        self.market_open_time = time(open_hour, open_minute)
        self.market_close_time = time(close_hour, close_minute)

    def session_state(self, ts: datetime) -> SessionState:
        ts_local = ts.astimezone(self.tz)
        session_date = ts_local.date()
        market_open_dt = datetime.combine(session_date, self.market_open_time, self.tz)
        market_close_dt = datetime.combine(session_date, self.market_close_time, self.tz)
        minutes_from_open = int((ts_local - market_open_dt).total_seconds() // 60)
        minutes_to_close = int((market_close_dt - ts_local).total_seconds() // 60)

        if ts_local < market_open_dt - timedelta(minutes=1):
            phase = SessionPhase.PREMARKET
        elif market_open_dt <= ts_local < market_open_dt + timedelta(minutes=30):
            phase = SessionPhase.OPENING
        elif market_open_dt + timedelta(minutes=30) <= ts_local < market_close_dt - timedelta(minutes=30):
            phase = SessionPhase.REGULAR
        elif market_close_dt - timedelta(minutes=30) <= ts_local <= market_close_dt:
            phase = SessionPhase.CLOSING
        elif ts_local > market_close_dt:
            phase = SessionPhase.POSTMARKET
        else:
            phase = SessionPhase.CLOSED

        return SessionState(
            session_date=session_date,
            phase=phase,
            minutes_from_open=max(minutes_from_open, -999),
            minutes_to_close=minutes_to_close,
            market_open=market_open_dt,
            market_close=market_close_dt,
        )
