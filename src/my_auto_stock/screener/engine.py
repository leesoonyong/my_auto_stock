"""검색식 엔진.

다중 종목의 OHLCV 데이터에 검색식 조건을 적용하여
조건을 만족하는 종목을 반환한다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Mapping, Sequence

from my_auto_stock.screener.conditions import Condition
from my_auto_stock.strategy.base import Bar


@dataclass(frozen=True)
class ScreenResult:
    """검색식 매칭 결과."""

    symbol: str
    price: float
    screener: str
    matched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    extra: dict[str, str] = field(default_factory=dict)

    def to_message(self) -> str:
        """알림 메시지로 변환."""
        return (
            f"📈 [{self.screener}] {self.symbol} 매칭\n"
            f"  현재가: {self.price:,.0f}원\n"
            f"  시각: {self.matched_at.strftime('%Y-%m-%d %H:%M:%S')}"
        )


class Screener:
    """검색식 엔진.

    하나의 Condition 트리를 받아 다중 종목에 적용한다.
    """

    def __init__(self, name: str, condition: Condition) -> None:
        self.name = name
        self.condition = condition

    def scan(self, symbol_bars: Mapping[str, Sequence[Bar]]) -> list[ScreenResult]:
        """종목 코드 → bar 시퀀스 매핑을 받아 매칭 결과를 반환한다."""
        results: list[ScreenResult] = []
        for symbol, bars in symbol_bars.items():
            if not bars:
                continue
            if self.condition.evaluate(bars):
                results.append(
                    ScreenResult(
                        symbol=symbol,
                        price=bars[-1].close,
                        screener=self.name,
                    )
                )
        return results
