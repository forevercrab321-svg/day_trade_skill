from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.backtest.metrics import compute_trade_metrics
from src.core.clock import MarketClock
from src.core.config import load_app_config
from src.core.enums import ActionType, OrderType, Side, SignalDirection
from src.core.models import BacktestResult, MetaDecision, OrderIntent, TradeRecord
from src.data.cache import MarketCache
from src.data.loaders import DataLoader
from src.execution.paper_broker import PaperBroker
from src.features.intraday_features import compute_intraday_features
from src.features.microstructure_features import compute_microstructure_features
from src.features.regime_features import classify_regime
from src.risk.kill_switch import KillSwitch
from src.risk.risk_manager import RiskLedger, RiskManager
from src.risk.session_guard import SessionGuard
from src.strategies.meta_engine import MetaDecisionEngine
from src.strategies.schwartz_engine import SchwartzEngine
from src.strategies.simons_engine import SimonsEngine
from src.strategies.tudor_engine import TudorEngine


@dataclass
class ActiveTrade:
    side: Side
    quantity: int
    entry_time: pd.Timestamp
    entry_price: float
    stop_price: float
    take_profit_price: float
    strategy_name: str
    regime: str
    reason_codes: list[str]


class BacktestEngine:
    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root)
        self.config = load_app_config(self.project_root)
        default_cfg = self.config.default
        broker_cfg = self.config.brokers.get("paper", {})
        self.market_clock = MarketClock(
            timezone=default_cfg.get("default_timezone", "America/New_York"),
            market_open=default_cfg.get("market_open", "09:30"),
            market_close=default_cfg.get("market_close", "16:00"),
        )
        self.session_guard = SessionGuard(
            self.market_clock,
            no_trade_first_n_minutes=int(default_cfg.get("no_trade_first_n_minutes", 5)),
            flatten_minutes_before_close=int(default_cfg.get("force_flatten_minutes_before_close", 10)),
        )
        self.cache = MarketCache(self.project_root / default_cfg["data"]["cache_db"])
        self.loader = DataLoader(cache=self.cache, timezone=default_cfg.get("default_timezone", "America/New_York"))
        self.paper_broker = PaperBroker(
            starting_cash=float(broker_cfg.get("starting_cash", 100000)),
            slippage_bps=float(default_cfg["execution"].get("slippage_bps", 1.5)),
            commission_per_share=float(default_cfg["execution"].get("commission_per_share", 0.003)),
            min_commission=float(default_cfg["execution"].get("min_commission", 1.0)),
        )
        self.risk_manager = RiskManager(self.config.risk, kill_switch=KillSwitch(bool(self.config.risk["risk"].get("kill_switch", False))))
        self.meta_engine = MetaDecisionEngine()
        self.engines = [SimonsEngine(), TudorEngine(), SchwartzEngine()]

    def prepare_data(self, path: str | Path, timeframe: str = "1min") -> pd.DataFrame:
        frame = self.loader.load_csv(path, timeframe=timeframe)
        frame = compute_intraday_features(frame)
        frame = compute_microstructure_features(frame)
        frame = classify_regime(frame)
        frame = frame.reset_index(drop=True)
        return frame

    def _trade_side(self, direction: SignalDirection) -> Side:
        return Side.BUY if direction == SignalDirection.LONG else Side.SELL

    def run(self, path: str | Path, symbol: str, timeframe: str = "1min", strategy: str = "all") -> BacktestResult:
        df = self.prepare_data(path, timeframe=timeframe)
        df = df[df["symbol"] == symbol].reset_index(drop=True)
        if len(df) < 12:
            raise ValueError("Not enough bars for backtest")

        ledger = RiskLedger(
            starting_equity=self.paper_broker.portfolio.starting_cash,
            current_equity=self.paper_broker.portfolio.starting_cash,
        )
        active_trade: ActiveTrade | None = None
        trades: list[TradeRecord] = []
        equity_curve: list[dict] = []
        warmup = min(max(10, 1), len(df) - 2)

        for i in range(warmup, len(df) - 1):
            window = df.iloc[: i + 1].copy()
            current = window.iloc[-1]
            next_bar = df.iloc[i + 1]
            session = self.session_guard.state(current["timestamp"])
            marks = {symbol: float(current["close"])}
            ledger.current_equity = self.paper_broker.portfolio.mark_to_market(marks)
            equity_curve.append({"timestamp": current["timestamp"].isoformat(), "equity": ledger.current_equity})

            if active_trade is not None:
                exit_price = None
                if active_trade.side == Side.BUY:
                    if current["low"] <= active_trade.stop_price:
                        exit_price = active_trade.stop_price
                    elif current["high"] >= active_trade.take_profit_price:
                        exit_price = active_trade.take_profit_price
                else:
                    if current["high"] >= active_trade.stop_price:
                        exit_price = active_trade.stop_price
                    elif current["low"] <= active_trade.take_profit_price:
                        exit_price = active_trade.take_profit_price

                time_stop = (current["timestamp"] - active_trade.entry_time).total_seconds() / 60 >= 30
                flatten_window = "flatten_window" in session.notes
                if exit_price is None and (time_stop or flatten_window):
                    exit_price = float(next_bar["open"])

                if exit_price is not None:
                    exit_side = Side.SELL if active_trade.side == Side.BUY else Side.BUY
                    intent = OrderIntent(
                        timestamp=next_bar["timestamp"].to_pydatetime(),
                        symbol=symbol,
                        side=exit_side,
                        order_type=OrderType.MARKET,
                        quantity=active_trade.quantity,
                        limit_price=float(exit_price),
                        paper=True,
                        human_confirm_required=False,
                        reason_codes=["exit_rule_triggered"],
                    )
                    fill = self.paper_broker.submit_order(intent)
                    position = self.paper_broker.get_positions().get(symbol)
                    realized = 0.0 if position is None else position.realized_pnl
                    gross_pnl = ((exit_price - active_trade.entry_price) * active_trade.quantity) if active_trade.side == Side.BUY else ((active_trade.entry_price - exit_price) * active_trade.quantity)
                    trades.append(
                        TradeRecord(
                            symbol=symbol,
                            entry_time=active_trade.entry_time.to_pydatetime(),
                            exit_time=next_bar["timestamp"].to_pydatetime(),
                            side=active_trade.side,
                            quantity=active_trade.quantity,
                            entry_price=active_trade.entry_price,
                            exit_price=float(exit_price),
                            gross_pnl=round(gross_pnl, 4),
                            net_pnl=round(gross_pnl - (fill.commission if fill else 0.0), 4),
                            hold_minutes=round((next_bar["timestamp"] - active_trade.entry_time).total_seconds() / 60, 2),
                            setup_name=active_trade.strategy_name,
                            regime=active_trade.regime,
                            reason_codes=active_trade.reason_codes,
                        )
                    )
                    ledger.day_loss = min(0.0, sum(t.net_pnl for t in trades))
                    if trades[-1].net_pnl < 0:
                        ledger.consecutive_losses += 1
                    else:
                        ledger.consecutive_losses = 0
                    active_trade = None

            if active_trade is not None or session.do_not_trade:
                continue

            outputs = [engine.evaluate(window) for engine in self.engines]
            decision = self.meta_engine.decide(symbol=symbol, outputs=outputs, live_mode=False, human_confirm_required=True)
            tactical_output = next((output for output in outputs if output.engine_name == "tactical_tape_technical" and output.setup_name), None)
            if tactical_output is None or decision.action not in {ActionType.PAPER_LONG, ActionType.PAPER_SHORT}:
                continue

            direction = decision.direction
            entry_price = float(next_bar["open"])
            stop_price = float(tactical_output.stop_zone[0] if direction == SignalDirection.LONG else tactical_output.stop_zone[1])
            take_profit = float(tactical_output.take_profit_zone[1] if direction == SignalDirection.LONG else tactical_output.take_profit_zone[0])
            avg_volume = float(window["volume"].tail(20).mean())
            spread_bps = float(current.get("spread_bps", 0.0))
            risk = self.risk_manager.evaluate(
                decision=decision,
                ledger=ledger,
                entry_price=entry_price,
                stop_price=stop_price,
                avg_volume=avg_volume,
                spread_bps=spread_bps,
            )
            if not risk.approved:
                continue

            intent = OrderIntent(
                timestamp=next_bar["timestamp"].to_pydatetime(),
                symbol=symbol,
                side=self._trade_side(direction),
                order_type=OrderType.MARKET,
                quantity=risk.max_size,
                limit_price=entry_price,
                stop_price=stop_price,
                take_profit_price=take_profit,
                strategy_name=tactical_output.setup_name or "TACTICAL",
                human_confirm_required=False,
                paper=True,
                reason_codes=decision.reason_codes,
            )
            fill = self.paper_broker.submit_order(intent)
            if fill is None:
                continue
            ledger.open_positions = 1
            active_trade = ActiveTrade(
                side=fill.side,
                quantity=fill.quantity,
                entry_time=next_bar["timestamp"],
                entry_price=fill.price,
                stop_price=stop_price,
                take_profit_price=take_profit,
                strategy_name=tactical_output.setup_name or "TACTICAL",
                regime=decision.regime.value,
                reason_codes=decision.reason_codes,
            )

        final_equity = self.paper_broker.portfolio.mark_to_market({symbol: float(df.iloc[-1]["close"])})
        equity_curve.append({"timestamp": df.iloc[-1]["timestamp"].isoformat(), "equity": final_equity})
        metrics = compute_trade_metrics(trades, equity_curve)
        metrics["final_equity"] = round(final_equity, 2)
        return BacktestResult(
            strategy_name=strategy,
            symbol=symbol,
            timeframe=timeframe,
            start=df.iloc[0]["timestamp"].to_pydatetime(),
            end=df.iloc[-1]["timestamp"].to_pydatetime(),
            trades=trades,
            equity_curve=equity_curve,
            metrics=metrics,
            config_snapshot=self.config.model_dump(),
            warnings=["No live trading enabled.", "Backtest uses next-bar open entries with configurable slippage and commission."],
        )
