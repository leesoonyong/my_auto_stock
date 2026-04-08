"""CLI 진입점.

표준 라이브러리 argparse를 사용하여 외부 의존성 없이 동작한다.
실제 운영에서는 Typer로 대체 가능하다.
"""

from __future__ import annotations

import argparse
import sys

from my_auto_stock import __version__
from my_auto_stock.backtest.engine import BacktestEngine
from my_auto_stock.config import AppConfig
from my_auto_stock.data.collector import MarketDataCollector
from my_auto_stock.engine import TradingEngine
from my_auto_stock.strategy.rsi import RSIStrategy
from my_auto_stock.strategy.sma_cross import SMACrossStrategy


STRATEGIES = {
    "sma_cross": SMACrossStrategy,
    "rsi": RSIStrategy,
}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="my_auto_stock",
        description="한국 주식 자동매매 시스템 (BMAD-METHOD)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="라이브/페이퍼 트레이딩 1 사이클 실행")
    p_run.add_argument("--strategy", choices=list(STRATEGIES.keys()), default="sma_cross")
    p_run.add_argument("--symbols", nargs="+", default=["005930"])

    p_bt = sub.add_parser("backtest", help="전략 백테스트")
    p_bt.add_argument("--strategy", choices=list(STRATEGIES.keys()), default="sma_cross")
    p_bt.add_argument("--symbol", default="005930")
    p_bt.add_argument("--days", type=int, default=200)
    p_bt.add_argument("--cash", type=float, default=10_000_000.0)

    sub.add_parser("info", help="설정 정보 출력")

    return parser


def cmd_run(args: argparse.Namespace) -> int:
    config = AppConfig.from_env()
    strategy = STRATEGIES[args.strategy]()
    engine = TradingEngine(config=config, strategy=strategy, symbols=args.symbols)
    orders = engine.tick()
    print(f"[run] mode={config.mode} strategy={args.strategy} symbols={args.symbols}")
    print(f"[run] executed {len(orders)} orders")
    print(f"[run] equity={engine.portfolio.equity:,.0f} cash={engine.portfolio.cash:,.0f}")
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    strategy = STRATEGIES[args.strategy]()
    collector = MarketDataCollector()
    bars = collector.fetch_daily_bars(args.symbol, days=args.days)
    bt = BacktestEngine(strategy=strategy, initial_cash=args.cash)
    result = bt.run(bars)
    print(f"[backtest] strategy={args.strategy} symbol={args.symbol} days={args.days}")
    print(f"  initial_equity = {result.initial_equity:,.0f}")
    print(f"  final_equity   = {result.final_equity:,.0f}")
    print(f"  total_return   = {result.metrics['total_return']:.2%}")
    print(f"  mdd            = {result.metrics['mdd']:.2%}")
    print(f"  sharpe         = {result.metrics['sharpe']:.2f}")
    print(f"  volatility     = {result.metrics['volatility']:.2%}")
    print(f"  trades         = {len(result.orders)}")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    config = AppConfig.from_env()
    print("my_auto_stock")
    print(f"  version       = {__version__}")
    print(f"  mode          = {config.mode}")
    print(f"  initial_cash  = {config.initial_cash:,.0f} {config.base_currency}")
    print(f"  timezone      = {config.timezone}")
    print(f"  strategies    = {list(STRATEGIES.keys())}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "backtest":
        return cmd_backtest(args)
    if args.command == "info":
        return cmd_info(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
