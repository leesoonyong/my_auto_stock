"""백테스트 성과 지표 계산."""

from __future__ import annotations

import math
from typing import Sequence


def compute_metrics(equity_curve: Sequence[float]) -> dict[str, float]:
    """주요 성과 지표(누적수익률, MDD, Sharpe)를 계산한다.

    의존성을 줄이기 위해 numpy 없이 구현한다.
    """
    if len(equity_curve) < 2:
        return {
            "total_return": 0.0,
            "mdd": 0.0,
            "sharpe": 0.0,
            "volatility": 0.0,
        }

    initial = equity_curve[0]
    final = equity_curve[-1]
    total_return = (final / initial) - 1.0 if initial > 0 else 0.0

    # 일별 수익률
    returns = [
        (equity_curve[i] / equity_curve[i - 1]) - 1.0
        for i in range(1, len(equity_curve))
        if equity_curve[i - 1] > 0
    ]

    if not returns:
        return {
            "total_return": total_return,
            "mdd": 0.0,
            "sharpe": 0.0,
            "volatility": 0.0,
        }

    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / len(returns)
    std = math.sqrt(variance)

    # 연환산 (252 거래일 가정)
    volatility = std * math.sqrt(252)
    sharpe = (mean * 252) / volatility if volatility > 0 else 0.0

    # Max Drawdown
    peak = equity_curve[0]
    mdd = 0.0
    for value in equity_curve:
        if value > peak:
            peak = value
        if peak > 0:
            drawdown = (value / peak) - 1.0
            if drawdown < mdd:
                mdd = drawdown

    return {
        "total_return": total_return,
        "mdd": mdd,
        "sharpe": sharpe,
        "volatility": volatility,
    }
