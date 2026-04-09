"""백테스트 엔진.

과거 OHLCV 데이터를 순회하면서 전략을 실행하고
가상 포트폴리오에 주문을 적용한다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from my_auto_stock.backtest.metrics import compute_metrics
from my_auto_stock.config import RiskConfig
from my_auto_stock.domain.order import Order
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.execution.paper_broker import PaperBroker
from my_auto_stock.risk.manager import RiskManager
from my_auto_stock.strategy.base import Bar, BaseStrategy


@dataclass
class BacktestResult:
    """백테스트 결과."""

    initial_equity: float
    final_equity: float
    equity_curve: list[float]
    orders: list[Order]
    metrics: dict[str, float] = field(default_factory=dict)

    @property
    def total_return_pct(self) -> float:
        if self.initial_equity == 0:
            return 0.0
        return (self.final_equity / self.initial_equity) - 1.0


class BacktestEngine:
    """단일 종목 전략 백테스트 엔진."""

    def __init__(
        self,
        strategy: BaseStrategy,
        initial_cash: float = 10_000_000.0,
        risk_config: RiskConfig | None = None,
        warmup: int = 30,
    ) -> None:
        self.strategy = strategy
        self.initial_cash = initial_cash
        self.risk_config = risk_config or RiskConfig()
        self.warmup = warmup

    def run(self, bars: Sequence[Bar]) -> BacktestResult:
        portfolio = Portfolio(cash=self.initial_cash)
        broker = PaperBroker()
        risk = RiskManager(self.risk_config)
        orders: list[Order] = []
        equity_curve: list[float] = []

        for i in range(len(bars)):
            window = bars[: i + 1]
            current_bar = window[-1]
            broker.set_quote(current_bar.symbol, current_bar.close)
            portfolio.mark_to_market({current_bar.symbol: current_bar.close})

            if i < self.warmup:
                equity_curve.append(portfolio.equity)
                continue

            # 1) 손절/익절 강제 청산
            for symbol, _reason in risk.force_exit_signals(portfolio):
                pos = portfolio.get(symbol)
                if pos:
                    order = Order(
                        symbol=symbol,
                        side="SELL",
                        quantity=pos.quantity,
                        price=current_bar.close,
                    )
                    filled = broker.submit(order)
                    portfolio.sell(symbol, filled.filled_quantity, filled.avg_fill_price)
                    orders.append(filled)

            # 2) 전략 신호 생성 및 실행
            signals = self.strategy.generate_signals(window)
            for sig in signals:
                decision = risk.evaluate(sig, portfolio)
                if decision.action != "APPROVE":
                    continue
                order = Order(
                    symbol=sig.symbol,
                    side=sig.side if sig.side != "HOLD" else "BUY",
                    quantity=decision.quantity,
                    price=sig.price,
                )
                filled = broker.submit(order)
                if filled.side == "BUY":
                    portfolio.buy(
                        sig.symbol, filled.filled_quantity, filled.avg_fill_price
                    )
                else:
                    portfolio.sell(
                        sig.symbol, filled.filled_quantity, filled.avg_fill_price
                    )
                orders.append(filled)

            equity_curve.append(portfolio.equity)

        result = BacktestResult(
            initial_equity=self.initial_cash,
            final_equity=portfolio.equity,
            equity_curve=equity_curve,
            orders=orders,
        )
        result.metrics = compute_metrics(equity_curve)
        return result
