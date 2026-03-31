from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from src.core.enums import ActionType, OrderStatus, OrderType, Regime, RiskState, SessionPhase, Side, SignalDirection


class MarketBar(BaseModel):
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    bid: float | None = None
    ask: float | None = None
    timeframe: str = "1min"
    venue: str | None = None

    @property
    def mid_price(self) -> float:
        if self.bid is not None and self.ask is not None:
            return (self.bid + self.ask) / 2
        return self.close

    @property
    def spread_bps(self) -> float:
        if self.bid is None or self.ask is None or self.mid_price == 0:
            return 0.0
        return ((self.ask - self.bid) / self.mid_price) * 10000


class Signal(BaseModel):
    timestamp: datetime
    symbol: str
    direction: SignalDirection
    score: float
    confidence: float
    reason_codes: list[str] = Field(default_factory=list)
    expected_holding_minutes: int = 0
    features: dict[str, float | int | str | bool] = Field(default_factory=dict)


class TradeIdea(BaseModel):
    timestamp: datetime
    symbol: str
    setup_name: str
    direction: SignalDirection
    entry_zone: tuple[float, float]
    stop_zone: tuple[float, float]
    take_profit_zone: tuple[float, float]
    expected_holding_minutes: int
    rationale: list[str] = Field(default_factory=list)
    notrade_reasons: list[str] = Field(default_factory=list)


class RiskDecision(BaseModel):
    approved: bool
    risk_state: RiskState
    max_size: int
    risk_amount: float
    stop_price: float | None = None
    kill_switch_active: bool = False
    reason_codes: list[str] = Field(default_factory=list)


class OrderIntent(BaseModel):
    timestamp: datetime
    symbol: str
    side: Side
    order_type: OrderType
    quantity: int
    limit_price: float | None = None
    stop_price: float | None = None
    take_profit_price: float | None = None
    strategy_name: str = "meta"
    human_confirm_required: bool = True
    paper: bool = True
    reason_codes: list[str] = Field(default_factory=list)


class Position(BaseModel):
    symbol: str
    quantity: int = 0
    avg_price: float = 0.0
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    entry_time: datetime | None = None
    strategy_name: str | None = None

    @property
    def market_value(self) -> float:
        return self.quantity * self.avg_price


class FillEvent(BaseModel):
    timestamp: datetime
    order_id: str
    symbol: str
    side: Side
    quantity: int
    price: float
    commission: float = 0.0
    slippage: float = 0.0
    status: OrderStatus = OrderStatus.FILLED


class SessionState(BaseModel):
    session_date: date
    phase: SessionPhase
    do_not_trade: bool = False
    minutes_from_open: int = 0
    minutes_to_close: int = 0
    market_open: datetime | None = None
    market_close: datetime | None = None
    notes: list[str] = Field(default_factory=list)


class StrategyOutput(BaseModel):
    engine_name: str
    timestamp: datetime
    symbol: str
    regime: Regime = Regime.UNKNOWN
    bias: SignalDirection = SignalDirection.FLAT
    long_score: float = 0.0
    short_score: float = 0.0
    confidence: float = 0.0
    expected_holding_minutes: int = 0
    setup_name: str | None = None
    entry_zone: tuple[float, float] | None = None
    stop_zone: tuple[float, float] | None = None
    take_profit_zone: tuple[float, float] | None = None
    risk_state: RiskState = RiskState.NORMAL
    do_not_trade: bool = False
    reason_codes: list[str] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class MetaDecision(BaseModel):
    timestamp: datetime
    symbol: str
    action: ActionType
    confidence: float
    regime: Regime
    risk_state: RiskState
    paper_allowed: bool
    live_allowed: bool
    human_confirm_required: bool
    direction: SignalDirection = SignalDirection.FLAT
    reason_codes: list[str] = Field(default_factory=list)
    supporting_engines: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class TradeRecord(BaseModel):
    symbol: str
    entry_time: datetime
    exit_time: datetime
    side: Side
    quantity: int
    entry_price: float
    exit_price: float
    gross_pnl: float
    net_pnl: float
    max_adverse_excursion: float = 0.0
    max_favorable_excursion: float = 0.0
    hold_minutes: float = 0.0
    setup_name: str | None = None
    regime: str | None = None
    reason_codes: list[str] = Field(default_factory=list)


class BacktestResult(BaseModel):
    strategy_name: str
    symbol: str
    timeframe: str
    start: datetime
    end: datetime
    trades: list[TradeRecord]
    equity_curve: list[dict[str, Any]]
    metrics: dict[str, float | int | str]
    config_snapshot: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
