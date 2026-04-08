"""Position 도메인 모델."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Position:
    """보유 포지션.

    quantity가 0이 되면 청산된 것으로 간주한다.
    """

    symbol: str
    quantity: int
    avg_price: float
    current_price: float = 0.0

    @property
    def market_value(self) -> float:
        """시가 평가금액."""
        return self.quantity * self.current_price

    @property
    def cost_basis(self) -> float:
        """평균 매입 원가."""
        return self.quantity * self.avg_price

    @property
    def unrealized_pnl(self) -> float:
        """평가 손익."""
        return self.market_value - self.cost_basis

    @property
    def unrealized_pnl_pct(self) -> float:
        """평가 손익률."""
        if self.cost_basis == 0:
            return 0.0
        return self.unrealized_pnl / self.cost_basis

    def add(self, quantity: int, price: float) -> None:
        """매수 시 평균 단가 갱신."""
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        new_qty = self.quantity + quantity
        self.avg_price = (
            (self.avg_price * self.quantity) + (price * quantity)
        ) / new_qty
        self.quantity = new_qty

    def reduce(self, quantity: int) -> float:
        """매도 시 실현 손익을 반환한다."""
        if quantity <= 0 or quantity > self.quantity:
            raise ValueError(f"invalid reduce quantity: {quantity}")
        realized = (self.current_price - self.avg_price) * quantity
        self.quantity -= quantity
        return realized
