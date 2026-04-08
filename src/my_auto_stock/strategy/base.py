"""전략 추상 베이스 클래스."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from my_auto_stock.domain.signal import Signal


class Bar:
    """OHLCV 단일 봉 (의존성 최소화를 위해 자체 정의).

    실제 운영 시 pandas.DataFrame을 사용해도 무방하다.
    """

    __slots__ = ("symbol", "timestamp", "open", "high", "low", "close", "volume")

    def __init__(
        self,
        symbol: str,
        timestamp,
        open: float,
        high: float,
        low: float,
        close: float,
        volume: int,
    ) -> None:
        self.symbol = symbol
        self.timestamp = timestamp
        self.open = open
        self.high = high
        self.low = low
        self.close = close
        self.volume = volume


class BaseStrategy(ABC):
    """모든 전략의 추상 베이스.

    구현체는 `generate_signals(bars)`만 구현하면 된다.
    """

    name: str = "base"

    @abstractmethod
    def generate_signals(self, bars: Sequence[Bar]) -> list[Signal]:
        """OHLCV 시퀀스로부터 매매 신호 리스트를 생성한다.

        Args:
            bars: 시간 오름차순 OHLCV 봉 리스트.

        Returns:
            발생한 Signal들. 없으면 빈 리스트.
        """
        raise NotImplementedError
