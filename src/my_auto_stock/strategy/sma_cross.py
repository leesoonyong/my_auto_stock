"""SMA(단순이동평균선) 골든/데드 크로스 전략."""

from __future__ import annotations

from typing import Sequence

from my_auto_stock.domain.signal import Signal
from my_auto_stock.strategy.base import Bar, BaseStrategy


class SMACrossStrategy(BaseStrategy):
    """단기 SMA가 장기 SMA를 상향 돌파하면 매수, 하향 돌파하면 매도."""

    name = "sma_cross"

    def __init__(self, short_window: int = 5, long_window: int = 20) -> None:
        if short_window >= long_window:
            raise ValueError("short_window must be < long_window")
        self.short_window = short_window
        self.long_window = long_window

    @staticmethod
    def _sma(values: Sequence[float], window: int) -> float:
        return sum(values[-window:]) / window

    def generate_signals(self, bars: Sequence[Bar]) -> list[Signal]:
        if len(bars) < self.long_window + 1:
            return []

        closes = [b.close for b in bars]

        prev_short = self._sma(closes[:-1], self.short_window)
        prev_long = self._sma(closes[:-1], self.long_window)
        curr_short = self._sma(closes, self.short_window)
        curr_long = self._sma(closes, self.long_window)

        last = bars[-1]

        # 골든 크로스
        if prev_short <= prev_long and curr_short > curr_long:
            return [
                Signal(
                    symbol=last.symbol,
                    side="BUY",
                    strength=0.8,
                    price=last.close,
                    timestamp=last.timestamp,
                    strategy=self.name,
                )
            ]
        # 데드 크로스
        if prev_short >= prev_long and curr_short < curr_long:
            return [
                Signal(
                    symbol=last.symbol,
                    side="SELL",
                    strength=0.8,
                    price=last.close,
                    timestamp=last.timestamp,
                    strategy=self.name,
                )
            ]
        return []
