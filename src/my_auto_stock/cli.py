"""CLI 진입점.

표준 라이브러리 argparse를 사용하여 외부 의존성 없이 동작한다.
실제 운영에서는 Typer로 대체 가능하다.
"""

from __future__ import annotations

import argparse
import sys

from my_auto_stock import __version__
from my_auto_stock.backtest.engine import BacktestEngine
from my_auto_stock.bot.telegram_bot import TelegramBot, TradingBot
from my_auto_stock.config import AppConfig
from my_auto_stock.data.collector import MarketDataCollector
from my_auto_stock.engine import TradingEngine
from my_auto_stock.screener.conditions import (
    AndCondition,
    PriceAboveSMA,
    PriceChangePct,
    RSIBetween,
    VolumeSurge,
)
from my_auto_stock.screener.engine import Screener
from my_auto_stock.strategy.rsi import RSIStrategy
from my_auto_stock.strategy.sma_cross import SMACrossStrategy


STRATEGIES = {
    "sma_cross": SMACrossStrategy,
    "rsi": RSIStrategy,
}


def default_screeners() -> list[Screener]:
    """기본 제공 검색식.

    사용자는 이 함수를 확장하거나 `screener/my_screeners.py` 등에서
    자유롭게 커스텀 검색식을 정의할 수 있다.
    """
    return [
        Screener(
            name="상승 모멘텀",
            condition=AndCondition(
                [
                    PriceAboveSMA(period=20),
                    PriceChangePct(min_pct=0.02, max_pct=0.30),
                    VolumeSurge(period=20, multiplier=1.5),
                    RSIBetween(period=14, min_rsi=40, max_rsi=75),
                ]
            ),
        ),
        Screener(
            name="과매도 반등",
            condition=AndCondition(
                [
                    RSIBetween(period=14, min_rsi=0, max_rsi=30),
                    PriceChangePct(min_pct=0.01, max_pct=0.30),
                ]
            ),
        ),
    ]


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

    p_scan = sub.add_parser("scan", help="검색식 1회 실행")
    p_scan.add_argument("--symbols", nargs="+", default=["005930", "000660", "035720", "207940", "005380"])

    p_bot = sub.add_parser("bot", help="텔레그램 봇 실행 (모의투자 전용)")
    p_bot.add_argument(
        "--symbols",
        nargs="+",
        default=["005930", "000660", "035720", "207940", "005380"],
        help="감시 대상 종목",
    )
    p_bot.add_argument("--iterations", type=int, default=None, help="디버그용 최대 tick 수")
    p_bot.add_argument("--interval", type=float, default=2.0, help="폴링 주기(초)")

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


def cmd_scan(args: argparse.Namespace) -> int:
    collector = MarketDataCollector()
    symbol_bars = collector.fetch_many(args.symbols)
    screeners = default_screeners()
    print(f"[scan] screeners={[s.name for s in screeners]} symbols={args.symbols}")
    total = 0
    for screener in screeners:
        results = screener.scan(symbol_bars)
        for r in results:
            print(r.to_message())
            print()
            total += 1
    if total == 0:
        print("[scan] 매칭된 종목이 없습니다.")
    return 0


def cmd_bot(args: argparse.Namespace) -> int:
    config = AppConfig.from_env()
    if config.mode != "paper":
        print("❌ 봇은 모의투자(paper) 모드에서만 실행 가능합니다.", file=sys.stderr)
        return 2
    if not config.telegram.is_configured:
        print(
            "❌ TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID 환경변수가 필요합니다.",
            file=sys.stderr,
        )
        return 2

    telegram = TelegramBot(
        bot_token=config.telegram.bot_token,
        chat_id=config.telegram.chat_id,
    )
    bot = TradingBot(
        config=config,
        screeners=default_screeners(),
        watchlist=args.symbols,
        telegram=telegram,
    )
    telegram.send(
        "🤖 my_auto_stock 모의투자 봇 시작\n"
        f"  감시 종목: {', '.join(args.symbols)}\n"
        f"  가상 시드: {config.initial_cash:,.0f}원\n"
        f"  손절: -{config.risk.stop_loss_pct:.0%} (매수가 기준)\n"
        f"  최대 보유: {config.risk.max_positions}종목\n\n"
        "/help 로 명령 목록 확인"
    )
    print(f"[bot] running. iterations={args.iterations} interval={args.interval}s")

    iterations = 0
    while args.iterations is None or iterations < args.iterations:
        telegram.poll_once()
        bot.tick()
        iterations += 1
        if args.iterations is None:
            import time

            time.sleep(args.interval)
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    config = AppConfig.from_env()
    print("my_auto_stock")
    print(f"  version         = {__version__}")
    print(f"  mode            = {config.mode}")
    print(f"  initial_cash    = {config.initial_cash:,.0f} {config.base_currency}")
    print(f"  timezone        = {config.timezone}")
    print(f"  strategies      = {list(STRATEGIES.keys())}")
    print(f"  max_positions   = {config.risk.max_positions}")
    print(f"  stop_loss_pct   = {config.risk.stop_loss_pct:.0%}")
    print(f"  take_profit_pct = {config.risk.take_profit_pct:.0%}")
    print(f"  telegram        = {'configured' if config.telegram.is_configured else 'NOT configured'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "backtest":
        return cmd_backtest(args)
    if args.command == "scan":
        return cmd_scan(args)
    if args.command == "bot":
        return cmd_bot(args)
    if args.command == "info":
        return cmd_info(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
