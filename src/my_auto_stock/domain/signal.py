"""매매 신호(Signal) Value Object."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

SignalSide = Literal["BUY", "SELL", "HOLD"]


@dataclass(frozen=True)
class Signal:
    """전략이 생성하는 매매 신호.

    Attributes:
        symbol: 종목 코드 (예: "005930").
        side: 매매 방향.
        strength: 신호 강도 0.0 ~ 1.0.
        price: 신호 발생 시점 가격.
        timestamp: 발생 시각 (timezone-aware).
        strategy: 신호를 생성한 전략 이름.
    """

    symbol: str
    side: SignalSide
    strength: float
    price: float
    timestamp: datetime
    strategy: str

    def __post_init__(self) -> None:
        if not 0.0 <= self.strength <= 1.0:
            raise ValueError(f"strength must be in [0,1], got {self.strength}")
        if self.price <= 0:
            raise ValueError(f"price must be positive, got {self.price}")
