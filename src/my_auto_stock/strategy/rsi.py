"""RSI(Relative Strength Index) 과매수/과매도 전략."""

from __future__ import annotations

from typing import Sequence

from my_auto_stock.domain.signal import Signal
from my_auto_stock.strategy.base import Bar, BaseStrategy


class RSIStrategy(BaseStrategy):
    """RSI < oversold 면 매수, RSI > overbought 면 매도."""

    name = "rsi"

    def __init__(
        self, period: int = 14, oversold: float = 30.0, overbought: float = 70.0
    ) -> None:
        self.period = period
        self.oversold = oversold
        self.overbought = overbought

    def _rsi(self, closes: Sequence[float]) -> float:
        gains = 0.0
        losses = 0.0
        for i in range(1, self.period + 1):
            diff = closes[-i] - closes[-i - 1]
            if diff >= 0:
                gains += diff
            else:
                losses -= diff
        if losses == 0:
            return 100.0
        rs = (gains / self.period) / (losses / self.period)
        return 100.0 - (100.0 / (1.0 + rs))

    def generate_signals(self, bars: Sequence[Bar]) -> list[Signal]:
        if len(bars) < self.period + 1:
            return []
        closes = [b.close for b in bars]
        rsi = self._rsi(closes)
        last = bars[-1]

        if rsi < self.oversold:
            return [
                Signal(
                    symbol=last.symbol,
                    side="BUY",
                    strength=min(1.0, (self.oversold - rsi) / self.oversold),
                    price=last.close,
                    timestamp=last.timestamp,
                    strategy=self.name,
                )
            ]
        if rsi > self.overbought:
            return [
                Signal(
                    symbol=last.symbol,
                    side="SELL",
                    strength=min(1.0, (rsi - self.overbought) / (100 - self.overbought)),
                    price=last.close,
                    timestamp=last.timestamp,
                    strategy=self.name,
                )
            ]
        return []
