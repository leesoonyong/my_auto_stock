"""리스크 매니저 단위 테스트."""

from datetime import datetime, timezone

from my_auto_stock.config import RiskConfig
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.domain.signal import Signal
from my_auto_stock.risk.manager import RiskManager


def _signal(side, price=70_000):
    return Signal(
        symbol="005930",
        side=side,
        strength=0.8,
        price=price,
        timestamp=datetime.now(timezone.utc),
        strategy="test",
    )


def test_buy_within_position_limit():
    pf = Portfolio(cash=1_000_000)
    risk = RiskManager(RiskConfig(max_position_pct=0.10))
    decision = risk.evaluate(_signal("BUY"), pf)
    assert decision.action == "APPROVE"
    # 1,000,000 * 10% = 100,000 → 70,000원에 1주만 가능
    assert decision.quantity == 1


def test_buy_rejected_on_daily_loss_limit():
    pf = Portfolio(cash=1_000_000)
    risk = RiskManager(RiskConfig(max_daily_loss_pct=0.03), daily_pnl_pct=-0.04)
    decision = risk.evaluate(_signal("BUY"), pf)
    assert decision.action == "REJECT"


def test_sell_rejected_when_no_position():
    pf = Portfolio(cash=1_000_000)
    risk = RiskManager(RiskConfig())
    decision = risk.evaluate(_signal("SELL"), pf)
    assert decision.action == "REJECT"


def test_sell_approves_full_position():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    risk = RiskManager(RiskConfig())
    decision = risk.evaluate(_signal("SELL"), pf)
    assert decision.action == "APPROVE"
    assert decision.quantity == 5


def test_force_exit_on_stop_loss_3pct():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    pf.mark_to_market({"005930": 67_000})  # -4.3%
    risk = RiskManager(RiskConfig(stop_loss_pct=0.03))
    exits = dict(risk.force_exit_signals(pf))
    assert "005930" in exits
    assert "STOP_LOSS" in exits["005930"]


def test_no_force_exit_when_drop_under_threshold():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    pf.mark_to_market({"005930": 69_000})  # -1.4%
    risk = RiskManager(RiskConfig(stop_loss_pct=0.03))
    assert risk.force_exit_signals(pf) == []


def test_force_exit_on_take_profit():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    pf.mark_to_market({"005930": 78_000})  # +11.4%
    risk = RiskManager(RiskConfig(take_profit_pct=0.10))
    exits = dict(risk.force_exit_signals(pf))
    assert "005930" in exits
    assert "TAKE_PROFIT" in exits["005930"]


def test_max_positions_limit():
    pf = Portfolio(cash=10_000_000)
    pf.buy("AAA", 1, 100_000)
    pf.buy("BBB", 1, 100_000)
    pf.buy("CCC", 1, 100_000)
    pf.buy("DDD", 1, 100_000)
    pf.buy("EEE", 1, 100_000)
    risk = RiskManager(RiskConfig(max_positions=5))
    decision = risk.evaluate(_signal("BUY", price=50_000), pf)
    # NEW_SYMBOL 종목 매수 시도 → 5종목 한도 도달로 거부
    assert decision.action == "REJECT"
    assert "max positions" in decision.reason


def test_manual_buy_validates_quantity():
    pf = Portfolio(cash=10_000_000)
    risk = RiskManager(RiskConfig(max_positions=5, max_position_pct=0.20))
    # 한도 = 10,000,000 * 20% = 2,000,000 → 70,000원에 28주
    ok = risk.evaluate_manual_buy("005930", 70_000, pf, quantity=10)
    assert ok.action == "APPROVE"
    assert ok.quantity == 10

    over = risk.evaluate_manual_buy("005930", 70_000, pf, quantity=100)
    assert over.action == "REJECT"
