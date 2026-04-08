"""전략 단위 테스트."""

from datetime import datetime, timedelta, timezone

from my_auto_stock.strategy.base import Bar
from my_auto_stock.strategy.rsi import RSIStrategy
from my_auto_stock.strategy.sma_cross import SMACrossStrategy


def _make_bars(prices: list[float], symbol: str = "005930") -> list[Bar]:
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [
        Bar(
            symbol=symbol,
            timestamp=base + timedelta(days=i),
            open=p,
            high=p * 1.01,
            low=p * 0.99,
            close=p,
            volume=100_000,
        )
        for i, p in enumerate(prices)
    ]


def test_sma_cross_generates_buy_on_golden_cross():
    # 25개 봉 100원 횡보 후 마지막 봉에서 급등 → 골든 크로스
    prices = [100.0] * 25 + [200.0]
    bars = _make_bars(prices)
    strat = SMACrossStrategy(short_window=5, long_window=20)
    signals = strat.generate_signals(bars)
    assert any(s.side == "BUY" for s in signals)


def test_sma_cross_generates_sell_on_dead_cross():
    # 25개 봉 100원 횡보 후 마지막 봉에서 급락 → 데드 크로스
    prices = [100.0] * 25 + [50.0]
    bars = _make_bars(prices)
    strat = SMACrossStrategy(short_window=5, long_window=20)
    signals = strat.generate_signals(bars)
    assert any(s.side == "SELL" for s in signals)


def test_sma_cross_no_signal_when_too_few_bars():
    bars = _make_bars([100.0] * 10)
    strat = SMACrossStrategy(short_window=5, long_window=20)
    assert strat.generate_signals(bars) == []


def test_rsi_oversold_triggers_buy():
    # 지속 하락 → RSI 낮아짐
    prices = [100.0 - i for i in range(20)]
    bars = _make_bars(prices)
    strat = RSIStrategy(period=14, oversold=30, overbought=70)
    signals = strat.generate_signals(bars)
    assert any(s.side == "BUY" for s in signals)


def test_rsi_overbought_triggers_sell():
    prices = [100.0 + i for i in range(20)]
    bars = _make_bars(prices)
    strat = RSIStrategy(period=14, oversold=30, overbought=70)
    signals = strat.generate_signals(bars)
    assert any(s.side == "SELL" for s in signals)
