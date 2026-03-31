# DAY TRADE SKILL

A modular intraday trading research and execution framework focused on research, backtesting, risk control, paper trading, and optional human-confirmed live execution hooks.

## Core principles

- Statistical edge before narrative
- Risk management before prediction
- Discipline before opinion
- No promise of profits
- Default mode is paper trading
- Live execution is off by default and requires human confirmation
- Day-flat bias: no overnight exposure by default

## System goals

This project provides:

- Historical OHLCV ingestion from CSV with a unified schema
- DuckDB caching
- Intraday feature generation
- Three strategy engines:
  - Statistical Intraday Engine
  - Macro-Regime Intraday Engine
  - Tactical Tape/Technical Engine
- Meta decision engine with structured JSON output
- Risk manager with kill switch, daily loss cap, position cap, spread and liquidity filters
- Paper broker with slippage and transaction cost modeling
- Backtest engine with next-bar execution assumptions
- Report generation
- Test coverage for the main path

## Architecture

```text
Data -> Cleaner -> Feature Layer -> Strategy Engines -> Meta Decision -> Risk Manager -> Paper Broker -> Backtest / Paper Simulation -> Reports
```

Modules:

- src/core: enums, models, config, logger, session clock, utilities
- src/data: loaders, cleaners, resampler, cache, schema
- src/features: intraday, regime, microstructure features
- src/strategies: simons, tudor, schwartz, meta engine
- src/risk: position sizing, session gating, kill switch, risk decisions
- src/execution: paper broker, order manager, portfolio, broker placeholders
- src/backtest: engine, metrics, report writer
- src/live: approval and dispatch placeholders
- src/tests: pytest coverage

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data format

Required columns:

- timestamp
- symbol
- open
- high
- low
- close
- volume

Optional columns:

- bid
- ask
- timeframe
- venue

Sample file: [data/raw/sample.csv](data/raw/sample.csv)

## CLI usage

Run from project root.

```bash
python -m src.cli doctor
python -m src.cli ingest-data --source csv --path data/raw/sample.csv
python -m src.cli backtest --strategy all --symbol SPY --tf 1min
python -m src.cli paper-run --symbol SPY --tf 1min
python -m src.cli simulate-day --symbol SPY --date 2026-03-20
python -m src.cli report --latest
```

## Backtest methodology

- Signals use only current and prior bars
- Entry execution uses next-bar open reference
- Slippage and commissions are configurable
- Session guard blocks opening cooldown entries and enforces end-of-day flatten window
- Tactical engine provides concrete entry, stop, and target zones
- Meta engine arbitrates conflicts across the three engines

## Risk controls

Implemented controls include:

- risk per trade
- daily max loss
- consecutive loss halt
- max position notional
- max open positions
- spread filter
- liquidity filter
- opening cooldown
- session-end flattening
- kill switch
- paper/live separation
- live mode off by default
- human confirmation required for live mode

## Live mode warning

Live adapters are placeholders only. Do not connect a real broker without adding:

- authenticated broker code
- order state reconciliation
- exchange-specific rate-limit handling
- approval workflow
- audit trail and monitoring
- production-grade exception handling

## Adding a new broker

1. Implement `BrokerBase`
2. Add authenticated order submission, cancellation, reconciliation, and flatten logic
3. Add config to [config/brokers.yaml](config/brokers.yaml)
4. Keep human confirmation enabled by default

## Adding a new strategy

1. Create a new engine under src/strategies
2. Return a `StrategyOutput`
3. Add the engine to the engine list in [src/backtest/engine.py](src/backtest/engine.py)
4. Update tests under [src/tests](src/tests)

## Reports

Backtest reports are written to [reports](reports). The latest report can be loaded with the CLI.

## FAQ

### Is this a profitability guarantee?
No.

### Does it place live orders automatically?
No, not by default.

### Does it support overnight positions?
No, default logic is intraday-flat.

## Next extensions

- walk-forward validation
- parameter sensitivity sweeps
- sector-relative and index-relative features
- news/event blackout integrations
- real Level 1 / Level 2 adapters
- authenticated Alpaca / IBKR / Binance connectors
- richer blotter analytics and Plotly charts
