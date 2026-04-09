"""텔레그램 알림 채널.

표준 라이브러리(urllib)만 사용하여 Telegram Bot API 를 호출한다.
테스트 시 http_client 를 주입해 네트워크 호출을 모킹할 수 있다.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Protocol

from my_auto_stock.notify.notifier import Notifier


class HttpClient(Protocol):
    """테스트 주입용 HTTP 클라이언트 프로토콜."""

    def post(self, url: str, data: dict[str, Any]) -> dict[str, Any]: ...

    def get(self, url: str, params: dict[str, Any]) -> dict[str, Any]: ...


class UrllibHttpClient:
    """표준 라이브러리 기반 HTTP 클라이언트 (외부 의존성 없음)."""

    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def post(self, url: str, data: dict[str, Any]) -> dict[str, Any]:
        body = urllib.parse.urlencode(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))

    def get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        query = urllib.parse.urlencode(params)
        full_url = f"{url}?{query}" if params else url
        req = urllib.request.Request(full_url, method="GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))


class TelegramNotifier(Notifier):
    """텔레그램 Bot API 로 메시지를 전송하는 Notifier.

    token 또는 chat_id 가 없으면 전송하지 않고 no-op 동작한다 (개발 편의).
    """

    API_BASE = "https://api.telegram.org"

    def __init__(
        self,
        bot_token: str | None,
        chat_id: str | None,
        http: HttpClient | None = None,
    ) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.http = http or UrllibHttpClient()
        self.sent_messages: list[str] = []  # 디버그/테스트용

    @property
    def enabled(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    def send(self, title: str, message: str) -> None:
        text = f"*{title}*\n{message}" if title else message
        self.sent_messages.append(text)

        if not self.enabled:
            # 설정이 없으면 콘솔 fallback
            import sys

            sys.stdout.write(f"[TG-OFFLINE] {text}\n")
            sys.stdout.flush()
            return

        url = f"{self.API_BASE}/bot{self.bot_token}/sendMessage"
        self.http.post(
            url,
            {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": "Markdown",
            },
        )
