"""도메인 모델 단위 테스트."""

from datetime import datetime, timezone

import pytest

from my_auto_stock.domain.order import Order
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.domain.position import Position
from my_auto_stock.domain.signal import Signal


def test_signal_validates_strength():
    with pytest.raises(ValueError):
        Signal(
            symbol="005930",
            side="BUY",
            strength=1.5,
            price=70_000,
            timestamp=datetime.now(timezone.utc),
            strategy="test",
        )


def test_order_notional_and_idempotency_key():
    o1 = Order(symbol="005930", side="BUY", quantity=10, price=70_000)
    assert o1.notional == 700_000
    assert o1.client_order_id.startswith("mas-")
    o2 = Order(symbol="005930", side="BUY", quantity=10, price=70_000)
    assert o1.client_order_id != o2.client_order_id


def test_position_pnl_calculation():
    pos = Position(symbol="005930", quantity=10, avg_price=70_000, current_price=77_000)
    assert pos.market_value == 770_000
    assert pos.unrealized_pnl == 70_000
    assert pos.unrealized_pnl_pct == pytest.approx(0.10)


def test_position_add_updates_average_price():
    pos = Position(symbol="005930", quantity=10, avg_price=70_000)
    pos.add(10, 80_000)
    assert pos.quantity == 20
    assert pos.avg_price == 75_000


def test_portfolio_buy_sell_realized_pnl():
    pf = Portfolio(cash=1_000_000)
    pf.buy("005930", 10, 70_000)
    assert pf.cash == 300_000
    pf.mark_to_market({"005930": 80_000})
    realized = pf.sell("005930", 10, 80_000)
    assert realized == 100_000
    assert pf.cash == 1_100_000
    assert pf.position_count == 0


def test_portfolio_insufficient_cash_raises():
    pf = Portfolio(cash=100_000)
    with pytest.raises(ValueError):
        pf.buy("005930", 10, 70_000)
