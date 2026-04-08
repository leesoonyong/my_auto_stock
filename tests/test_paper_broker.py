"""Paper broker 단위 테스트."""

from my_auto_stock.domain.order import Order
from my_auto_stock.execution.paper_broker import PaperBroker


def test_paper_broker_fills_buy_order_with_slippage():
    broker = PaperBroker(quotes={"005930": 70_000}, slippage_bps=10)
    order = Order(symbol="005930", side="BUY", quantity=10, price=70_000)
    filled = broker.submit(order)
    assert filled.status == "FILLED"
    assert filled.filled_quantity == 10
    # 슬리피지로 매수 체결가가 시세보다 높음
    assert filled.avg_fill_price > 70_000


def test_paper_broker_idempotency():
    broker = PaperBroker(quotes={"005930": 70_000})
    order = Order(symbol="005930", side="BUY", quantity=10, price=70_000)
    f1 = broker.submit(order)
    f2 = broker.submit(order)  # 동일 client_order_id
    assert f1.broker_order_id == f2.broker_order_id


def test_paper_broker_cancel_filled_returns_false():
    broker = PaperBroker(quotes={"005930": 70_000})
    order = Order(symbol="005930", side="BUY", quantity=10, price=70_000)
    filled = broker.submit(order)
    assert broker.cancel(filled.client_order_id) is False
