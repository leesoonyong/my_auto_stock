"""백테스트 엔진 통합 테스트."""

import pytest

from my_auto_stock.backtest.engine import BacktestEngine
from my_auto_stock.backtest.metrics import compute_metrics
from my_auto_stock.data.collector import MarketDataCollector
from my_auto_stock.strategy.sma_cross import SMACrossStrategy


def test_compute_metrics_basic():
    curve = [100.0, 101.0, 99.0, 102.0, 105.0]
    m = compute_metrics(curve)
    assert m["total_return"] == pytest.approx(0.05)
    assert m["mdd"] < 0
    assert "sharpe" in m


def test_backtest_runs_end_to_end():
    collector = MarketDataCollector(seed=7)
    bars = collector.fetch_daily_bars("005930", days=120)
    engine = BacktestEngine(
        strategy=SMACrossStrategy(short_window=5, long_window=20),
        initial_cash=10_000_000,
    )
    result = engine.run(bars)
    assert result.initial_equity == 10_000_000
    assert len(result.equity_curve) == 120
    assert "total_return" in result.metrics
    assert result.final_equity > 0
