from __future__ import annotations

from enum import Enum


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class ActionType(str, Enum):
    NO_TRADE = "NO_TRADE"
    WATCHLIST = "WATCHLIST"
    PAPER_LONG = "PAPER_LONG"
    PAPER_SHORT = "PAPER_SHORT"
    LIVE_LONG_CONFIRM = "LIVE_LONG_CONFIRM"
    LIVE_SHORT_CONFIRM = "LIVE_SHORT_CONFIRM"


class Regime(str, Enum):
    TREND = "trend"
    CHOPPY = "choppy"
    REVERSAL = "reversal"
    PANIC = "panic"
    SQUEEZE = "squeeze"
    UNKNOWN = "unknown"


class RiskState(str, Enum):
    NORMAL = "normal"
    CAUTION = "caution"
    DEFENSIVE = "defensive"
    HALT = "halt"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"
    BRACKET = "BRACKET"


class OrderStatus(str, Enum):
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class SignalDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


class SessionPhase(str, Enum):
    PREMARKET = "PREMARKET"
    OPENING = "OPENING"
    REGULAR = "REGULAR"
    CLOSING = "CLOSING"
    POSTMARKET = "POSTMARKET"
    CLOSED = "CLOSED"
