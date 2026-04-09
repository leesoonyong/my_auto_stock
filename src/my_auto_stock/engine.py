"""TradingEngine: 데이터 → 전략 → 리스크 → 주문 오케스트레이션."""

from __future__ import annotations

from my_auto_stock.config import AppConfig
from my_auto_stock.data.collector import MarketDataCollector
from my_auto_stock.domain.order import Order
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.execution.broker import BrokerClient
from my_auto_stock.execution.paper_broker import PaperBroker
from my_auto_stock.notify.notifier import ConsoleNotifier, Notifier
from my_auto_stock.risk.manager import RiskManager
from my_auto_stock.strategy.base import BaseStrategy


class TradingEngine:
    """매매 주기를 한 번 실행하는 단순 엔진.

    실 운영에서는 스케줄러가 `tick()`을 일정 주기로 호출한다.
    """

    def __init__(
        self,
        config: AppConfig,
        strategy: BaseStrategy,
        symbols: list[str],
        collector: MarketDataCollector | None = None,
        broker: BrokerClient | None = None,
        notifier: Notifier | None = None,
    ) -> None:
        self.config = config
        self.strategy = strategy
        self.symbols = symbols
        self.collector = collector or MarketDataCollector()
        self.broker = broker or PaperBroker()
        self.notifier = notifier or ConsoleNotifier()
        self.portfolio = Portfolio(cash=config.initial_cash)
        self.risk = RiskManager(config.risk)

    def tick(self) -> list[Order]:
        """1 사이클 실행. 발생한 주문 리스트를 반환한다."""
        executed: list[Order] = []

        # 1) 시세 갱신
        all_bars = self.collector.fetch_many(self.symbols)
        prices = {sym: bars[-1].close for sym, bars in all_bars.items()}
        self.portfolio.mark_to_market(prices)
        if isinstance(self.broker, PaperBroker):
            for sym, price in prices.items():
                self.broker.set_quote(sym, price)

        # 2) 손절/익절
        for symbol, reason in self.risk.force_exit_signals(self.portfolio):
            pos = self.portfolio.get(symbol)
            if pos:
                order = Order(
                    symbol=symbol,
                    side="SELL",
                    quantity=pos.quantity,
                    price=prices[symbol],
                )
                filled = self.broker.submit(order)
                self.portfolio.sell(
                    symbol, filled.filled_quantity, filled.avg_fill_price
                )
                executed.append(filled)
                self.notifier.send(
                    f"FORCE EXIT ({reason})",
                    f"{symbol} {filled.filled_quantity}주 @ {filled.avg_fill_price}",
                )

        # 3) 전략 신호
        for symbol, bars in all_bars.items():
            for sig in self.strategy.generate_signals(bars):
                decision = self.risk.evaluate(sig, self.portfolio)
                if decision.action != "APPROVE":
                    continue
                order = Order(
                    symbol=symbol,
                    side="BUY" if sig.side == "BUY" else "SELL",
                    quantity=decision.quantity,
                    price=sig.price,
                )
                filled = self.broker.submit(order)
                if filled.side == "BUY":
                    self.portfolio.buy(
                        symbol, filled.filled_quantity, filled.avg_fill_price
                    )
                else:
                    self.portfolio.sell(
                        symbol, filled.filled_quantity, filled.avg_fill_price
                    )
                executed.append(filled)
                self.notifier.send(
                    f"{filled.side} FILLED",
                    f"{symbol} {filled.filled_quantity}주 @ {filled.avg_fill_price}",
                )

        return executed
