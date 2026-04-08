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
    risk = RiskManager(RiskConfig(), daily_pnl_pct=-0.04)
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


def test_force_exit_on_stop_loss():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    pf.mark_to_market({"005930": 65_000})  # -7.1%
    risk = RiskManager(RiskConfig(stop_loss_pct=0.05))
    assert "005930" in risk.force_exit_signals(pf)


def test_force_exit_on_take_profit():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 5, 70_000)
    pf.mark_to_market({"005930": 78_000})  # +11.4%
    risk = RiskManager(RiskConfig(take_profit_pct=0.10))
    assert "005930" in risk.force_exit_signals(pf)
