"""브로커 클라이언트 추상화."""

from __future__ import annotations

from abc import ABC, abstractmethod

from my_auto_stock.domain.order import Order


class BrokerClient(ABC):
    """브로커 추상 인터페이스.

    paper / live 구현체는 이 인터페이스를 따른다.
    """

    @abstractmethod
    def submit(self, order: Order) -> Order:
        """주문을 전송하고 갱신된 Order(status, fill 정보)를 반환한다."""

    @abstractmethod
    def cancel(self, client_order_id: str) -> bool:
        """주문 취소. 성공 시 True."""

    @abstractmethod
    def get_quote(self, symbol: str) -> float:
        """현재가 조회."""
