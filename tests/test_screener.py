"""검색식 단위 테스트."""

from datetime import datetime, timedelta, timezone

from my_auto_stock.screener.conditions import (
    AndCondition,
    OrCondition,
    PriceAboveSMA,
    PriceChangePct,
    RSIBetween,
    VolumeSurge,
)
from my_auto_stock.screener.engine import Screener
from my_auto_stock.strategy.base import Bar


def _make_bars(
    prices: list[float], volumes: list[int] | None = None, symbol: str = "005930"
) -> list[Bar]:
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    volumes = volumes or [100_000] * len(prices)
    return [
        Bar(
            symbol=symbol,
            timestamp=base + timedelta(days=i),
            open=p,
            high=p * 1.01,
            low=p * 0.99,
            close=p,
            volume=v,
        )
        for i, (p, v) in enumerate(zip(prices, volumes))
    ]


def test_price_above_sma_true_when_price_over_average():
    bars = _make_bars([100.0] * 19 + [120.0])
    cond = PriceAboveSMA(period=20)
    assert cond.evaluate(bars) is True


def test_price_above_sma_false_with_insufficient_data():
    bars = _make_bars([100.0] * 5)
    assert PriceAboveSMA(period=20).evaluate(bars) is False


def test_price_change_pct_range():
    bars = _make_bars([100.0, 105.0])  # +5%
    assert PriceChangePct(min_pct=0.02, max_pct=0.10).evaluate(bars) is True
    assert PriceChangePct(min_pct=0.10, max_pct=0.20).evaluate(bars) is False


def test_volume_surge_detects_spike():
    bars = _make_bars(
        prices=[100.0] * 21,
        volumes=[100_000] * 20 + [500_000],
    )
    assert VolumeSurge(period=20, multiplier=2.0).evaluate(bars) is True


def test_volume_surge_no_spike():
    bars = _make_bars(
        prices=[100.0] * 21,
        volumes=[100_000] * 21,
    )
    assert VolumeSurge(period=20, multiplier=2.0).evaluate(bars) is False


def test_rsi_between_oversold():
    # 지속 하락 → RSI 낮음
    bars = _make_bars([100.0 - i for i in range(20)])
    assert RSIBetween(period=14, min_rsi=0, max_rsi=30).evaluate(bars) is True
    assert RSIBetween(period=14, min_rsi=60, max_rsi=100).evaluate(bars) is False


def test_and_or_conditions():
    bars = _make_bars([100.0] * 19 + [120.0])
    cond1 = PriceAboveSMA(period=20)
    cond2 = PriceChangePct(min_pct=0.10, max_pct=0.30)
    assert AndCondition([cond1, cond2]).evaluate(bars) is True
    assert OrCondition([cond1, PriceChangePct(min_pct=0.5, max_pct=1.0)]).evaluate(bars) is True

    # operator overload
    assert (cond1 & cond2).evaluate(bars) is True


def test_screener_scan_multi_symbol():
    # 삼성전자: 급등, 기아: 횡보
    samsung = _make_bars([100.0] * 19 + [120.0], symbol="005930")
    kia = _make_bars([100.0] * 20, symbol="000270")
    screener = Screener(
        name="breakout",
        condition=AndCondition(
            [PriceAboveSMA(period=20), PriceChangePct(min_pct=0.05, max_pct=0.30)]
        ),
    )
    results = screener.scan({"005930": samsung, "000270": kia})
    matched_symbols = {r.symbol for r in results}
    assert matched_symbols == {"005930"}
    assert results[0].to_message().startswith("📈")
