"""Paper(시뮬레이션) 브로커 구현."""

from __future__ import annotations

import uuid

from my_auto_stock.domain.order import Order
from my_auto_stock.execution.broker import BrokerClient


class PaperBroker(BrokerClient):
    """체결 시뮬레이션 브로커.

    주문은 즉시 체결되며, 슬리피지/수수료를 단순 모델로 적용한다.
    멱등성: 동일 client_order_id 재전송 시 캐시된 결과 반환.
    """

    def __init__(
        self,
        quotes: dict[str, float] | None = None,
        slippage_bps: float = 5.0,        # 0.05%
        commission_bps: float = 1.5,      # 0.015%
    ) -> None:
        self._quotes: dict[str, float] = quotes or {}
        self._submitted: dict[str, Order] = {}
        self.slippage_bps = slippage_bps
        self.commission_bps = commission_bps

    def set_quote(self, symbol: str, price: float) -> None:
        self._quotes[symbol] = price

    def get_quote(self, symbol: str) -> float:
        if symbol not in self._quotes:
            raise KeyError(f"unknown symbol: {symbol}")
        return self._quotes[symbol]

    def submit(self, order: Order) -> Order:
        # 멱등성: 동일 ID 재전송 시 캐시 반환
        if order.client_order_id in self._submitted:
            return self._submitted[order.client_order_id]

        quote = self._quotes.get(order.symbol, order.price)
        slippage = quote * (self.slippage_bps / 10_000)
        fill_price = quote + slippage if order.side == "BUY" else quote - slippage

        order.status = "FILLED"
        order.filled_quantity = order.quantity
        order.avg_fill_price = round(fill_price, 2)
        order.broker_order_id = f"paper-{uuid.uuid4().hex[:8]}"

        self._submitted[order.client_order_id] = order
        return order

    def cancel(self, client_order_id: str) -> bool:
        order = self._submitted.get(client_order_id)
        if not order:
            return False
        if order.status == "FILLED":
            return False
        order.status = "CANCELED"
        return True
