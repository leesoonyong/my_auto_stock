"""Order(주문) 도메인 모델."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

OrderSide = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT"]
OrderStatus = Literal["PENDING", "FILLED", "PARTIALLY_FILLED", "REJECTED", "CANCELED"]


def _new_client_order_id() -> str:
    """멱등성을 위한 client order id 생성."""
    return f"mas-{uuid.uuid4().hex[:12]}"


@dataclass
class Order:
    """주문 객체.

    client_order_id로 멱등성을 보장한다.
    """

    symbol: str
    side: OrderSide
    quantity: int
    price: float
    order_type: OrderType = "MARKET"
    status: OrderStatus = "PENDING"
    client_order_id: str = field(default_factory=_new_client_order_id)
    broker_order_id: str | None = None
    filled_quantity: int = 0
    avg_fill_price: float = 0.0
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive, got {self.quantity}")
        if self.price <= 0:
            raise ValueError(f"price must be positive, got {self.price}")

    @property
    def notional(self) -> float:
        """주문 명목금액."""
        return self.quantity * self.price
