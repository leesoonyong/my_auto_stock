"""Portfolio: 현금 + 보유 포지션의 집합."""

from __future__ import annotations

from dataclasses import dataclass, field

from my_auto_stock.domain.position import Position


@dataclass
class Portfolio:
    """포트폴리오 상태.

    cash + sum(position.market_value) = equity.
    """

    cash: float
    positions: dict[str, Position] = field(default_factory=dict)
    realized_pnl: float = 0.0

    @property
    def equity(self) -> float:
        """총 자산 = 현금 + 시가평가금액."""
        return self.cash + sum(p.market_value for p in self.positions.values())

    @property
    def position_count(self) -> int:
        """보유 종목 수."""
        return sum(1 for p in self.positions.values() if p.quantity > 0)

    def get(self, symbol: str) -> Position | None:
        return self.positions.get(symbol)

    def buy(self, symbol: str, quantity: int, price: float) -> None:
        """매수 처리: 현금 차감 + 포지션 증가."""
        cost = quantity * price
        if cost > self.cash:
            raise ValueError(f"insufficient cash: need {cost}, have {self.cash}")
        self.cash -= cost
        if symbol in self.positions:
            self.positions[symbol].add(quantity, price)
        else:
            self.positions[symbol] = Position(
                symbol=symbol, quantity=quantity, avg_price=price, current_price=price
            )

    def sell(self, symbol: str, quantity: int, price: float) -> float:
        """매도 처리: 현금 증가 + 포지션 감소. 실현 손익 반환."""
        position = self.positions.get(symbol)
        if not position or position.quantity < quantity:
            raise ValueError(f"insufficient position: {symbol}")
        position.current_price = price
        realized = position.reduce(quantity)
        self.cash += quantity * price
        self.realized_pnl += realized
        if position.quantity == 0:
            del self.positions[symbol]
        return realized

    def mark_to_market(self, prices: dict[str, float]) -> None:
        """현재가로 모든 포지션을 평가한다."""
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].current_price = price
