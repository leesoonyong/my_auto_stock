"""검색식 조건(Condition) 모음.

각 조건은 OHLCV bar 시퀀스를 받아 True/False 로 평가한다.
사용자는 조건을 자유롭게 조합해 자신만의 검색식을 만들 수 있다.

예시:
    screener = Screener(
        name="my_breakout",
        condition=AndCondition([
            PriceAboveSMA(period=20),
            VolumeSurge(multiplier=2.0),
            RSIBetween(min_rsi=40, max_rsi=70),
        ]),
    )
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from my_auto_stock.strategy.base import Bar


class Condition(ABC):
    """검색식 조건 추상 베이스."""

    name: str = "condition"

    @abstractmethod
    def evaluate(self, bars: Sequence[Bar]) -> bool:
        """조건을 평가한다. 데이터 부족 시 False."""

    def __and__(self, other: "Condition") -> "AndCondition":
        return AndCondition([self, other])

    def __or__(self, other: "Condition") -> "OrCondition":
        return OrCondition([self, other])


class AndCondition(Condition):
    """모든 하위 조건이 True 일 때만 True."""

    name = "AND"

    def __init__(self, conditions: list[Condition]) -> None:
        if not conditions:
            raise ValueError("AndCondition requires at least one condition")
        self.conditions = conditions

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        return all(c.evaluate(bars) for c in self.conditions)


class OrCondition(Condition):
    """하위 조건 중 하나라도 True 면 True."""

    name = "OR"

    def __init__(self, conditions: list[Condition]) -> None:
        if not conditions:
            raise ValueError("OrCondition requires at least one condition")
        self.conditions = conditions

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        return any(c.evaluate(bars) for c in self.conditions)


class PriceAboveSMA(Condition):
    """현재가가 N일 단순이동평균선 위에 있다."""

    def __init__(self, period: int = 20) -> None:
        if period < 1:
            raise ValueError("period must be >= 1")
        self.period = period
        self.name = f"PriceAboveSMA({period})"

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        if len(bars) < self.period:
            return False
        sma = sum(b.close for b in bars[-self.period :]) / self.period
        return bars[-1].close > sma


class PriceChangePct(Condition):
    """직전 봉 대비 가격 변화율이 [min_pct, max_pct] 구간."""

    def __init__(self, min_pct: float, max_pct: float = 1.0) -> None:
        self.min_pct = min_pct
        self.max_pct = max_pct
        self.name = f"PriceChangePct({min_pct:.1%}~{max_pct:.1%})"

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        if len(bars) < 2 or bars[-2].close == 0:
            return False
        change = (bars[-1].close / bars[-2].close) - 1.0
        return self.min_pct <= change <= self.max_pct


class VolumeSurge(Condition):
    """현재 거래량이 N일 평균 거래량의 multiplier 배 이상."""

    def __init__(self, period: int = 20, multiplier: float = 2.0) -> None:
        self.period = period
        self.multiplier = multiplier
        self.name = f"VolumeSurge({period}d x{multiplier})"

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        if len(bars) < self.period + 1:
            return False
        avg = sum(b.volume for b in bars[-self.period - 1 : -1]) / self.period
        if avg == 0:
            return False
        return bars[-1].volume >= avg * self.multiplier


class RSIBetween(Condition):
    """RSI 가 [min_rsi, max_rsi] 구간에 있다."""

    def __init__(
        self, period: int = 14, min_rsi: float = 30.0, max_rsi: float = 70.0
    ) -> None:
        self.period = period
        self.min_rsi = min_rsi
        self.max_rsi = max_rsi
        self.name = f"RSI({period}) in [{min_rsi},{max_rsi}]"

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

    def evaluate(self, bars: Sequence[Bar]) -> bool:
        if len(bars) < self.period + 1:
            return False
        rsi = self._rsi([b.close for b in bars])
        return self.min_rsi <= rsi <= self.max_rsi
