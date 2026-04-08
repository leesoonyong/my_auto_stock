"""알림 채널 추상화."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Notifier(ABC):
    """알림 채널 추상."""

    @abstractmethod
    def send(self, title: str, message: str) -> None: ...


class ConsoleNotifier(Notifier):
    """콘솔에 알림을 출력하는 기본 구현 (개발/테스트용)."""

    def send(self, title: str, message: str) -> None:
        # logger 사용 권장이지만 MVP에서는 stdout
        import sys

        sys.stdout.write(f"[NOTIFY] {title}: {message}\n")
        sys.stdout.flush()
