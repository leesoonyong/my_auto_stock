"""Risk Manager: Signal을 검증하고 주문 수량을 결정한다."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from my_auto_stock.config import RiskConfig
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.domain.signal import Signal


RiskAction = Literal["APPROVE", "REJECT"]


@dataclass(frozen=True)
class RiskDecision:
    """리스크 검증 결과."""

    action: RiskAction
    quantity: int
    reason: str


class RiskManager:
    """포지션/손익 한도를 강제하는 리스크 매니저.

    규칙:
        1. 신규 매수 시 단일 종목 최대 비중(max_position_pct) 초과 금지.
        2. 동시 보유 종목 수가 max_positions(기본 5)를 초과할 수 없다.
        3. 일일 손실이 max_daily_loss_pct 도달 시 모든 신규 매수 거부.
        4. 보유 종목이 매수가 대비 stop_loss_pct(기본 -3%) 도달 시 강제 매도.
        5. 보유 종목이 매수가 대비 take_profit_pct 도달 시 익절 매도.
    """

    def __init__(self, config: RiskConfig, daily_pnl_pct: float = 0.0) -> None:
        self.config = config
        self.daily_pnl_pct = daily_pnl_pct

    def update_daily_pnl(self, daily_pnl_pct: float) -> None:
        self.daily_pnl_pct = daily_pnl_pct

    def evaluate(self, signal: Signal, portfolio: Portfolio) -> RiskDecision:
        """Signal을 평가하여 RiskDecision을 반환한다."""
        if signal.side == "HOLD":
            return RiskDecision("REJECT", 0, "HOLD signal")

        # 일일 손실 한도 초과 시 신규 매수 차단
        if (
            signal.side == "BUY"
            and self.daily_pnl_pct <= -self.config.max_daily_loss_pct
        ):
            return RiskDecision(
                "REJECT", 0, f"daily loss limit hit ({self.daily_pnl_pct:.2%})"
            )

        if signal.side == "BUY":
            return self._evaluate_buy(signal, portfolio)
        return self._evaluate_sell(signal, portfolio)

    def _evaluate_buy(self, signal: Signal, portfolio: Portfolio) -> RiskDecision:
        # 동시 보유 종목 수 제한 (신규 종목인 경우만 체크)
        existing = portfolio.get(signal.symbol)
        if existing is None and portfolio.position_count >= self.config.max_positions:
            return RiskDecision(
                "REJECT",
                0,
                f"max positions reached ({self.config.max_positions})",
            )

        equity = portfolio.equity
        max_notional = equity * self.config.max_position_pct

        # 기존 보유분 차감
        if existing:
            max_notional -= existing.market_value

        if max_notional <= 0:
            return RiskDecision("REJECT", 0, "position limit reached")

        # 매수 가능한 최대 수량 (현금 + 한도 모두 고려)
        affordable = min(max_notional, portfolio.cash)
        quantity = int(affordable // signal.price)

        if quantity <= 0:
            return RiskDecision("REJECT", 0, "insufficient cash for 1 share")

        return RiskDecision("APPROVE", quantity, "ok")

    def evaluate_manual_buy(
        self, symbol: str, price: float, portfolio: Portfolio, quantity: int | None = None
    ) -> RiskDecision:
        """텔레그램 등에서 들어온 수동 매수 요청을 검증한다.

        quantity 가 None 이면 단일 종목 최대 비중에 맞춰 자동 산정한다.
        """
        existing = portfolio.get(symbol)
        if existing is None and portfolio.position_count >= self.config.max_positions:
            return RiskDecision(
                "REJECT",
                0,
                f"max positions reached ({self.config.max_positions})",
            )

        equity = portfolio.equity
        max_notional = equity * self.config.max_position_pct
        if existing:
            max_notional -= existing.market_value

        if max_notional <= 0:
            return RiskDecision("REJECT", 0, "position limit reached")

        affordable = min(max_notional, portfolio.cash)
        max_qty = int(affordable // price)
        if max_qty <= 0:
            return RiskDecision("REJECT", 0, "insufficient cash for 1 share")

        final_qty = quantity if quantity is not None else max_qty
        if final_qty > max_qty:
            return RiskDecision(
                "REJECT",
                0,
                f"requested {final_qty} exceeds limit {max_qty}",
            )
        if final_qty <= 0:
            return RiskDecision("REJECT", 0, "quantity must be positive")
        return RiskDecision("APPROVE", final_qty, "ok")

    def _evaluate_sell(self, signal: Signal, portfolio: Portfolio) -> RiskDecision:
        position = portfolio.get(signal.symbol)
        if not position or position.quantity <= 0:
            return RiskDecision("REJECT", 0, "no position to sell")
        return RiskDecision("APPROVE", position.quantity, "ok")

    def force_exit_signals(self, portfolio: Portfolio) -> list[tuple[str, str]]:
        """손절/익절 강제 청산 대상을 반환한다.

        Returns:
            (symbol, reason) 튜플 리스트.
        """
        exits: list[tuple[str, str]] = []
        for symbol, pos in portfolio.positions.items():
            pnl_pct = pos.unrealized_pnl_pct
            if pnl_pct <= -self.config.stop_loss_pct:
                exits.append((symbol, f"STOP_LOSS {pnl_pct:.2%}"))
            elif pnl_pct >= self.config.take_profit_pct:
                exits.append((symbol, f"TAKE_PROFIT {pnl_pct:.2%}"))
        return exits
