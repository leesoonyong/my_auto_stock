"""애플리케이션 설정 로더.

환경변수 / .env 파일에서 설정을 읽는다. API Key는 절대 코드에 하드코딩하지 않는다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal


TradingMode = Literal["paper", "live"]


@dataclass(frozen=True)
class RiskConfig:
    """리스크 한도 설정."""

    max_position_pct: float = 0.10        # 단일 종목 최대 비중
    max_daily_loss_pct: float = 0.03      # 일 최대 손실
    stop_loss_pct: float = 0.05           # 손절 -5%
    take_profit_pct: float = 0.10         # 익절 +10%


@dataclass(frozen=True)
class AppConfig:
    """전역 설정."""

    mode: TradingMode = "paper"
    initial_cash: float = 10_000_000.0    # 초기 자본 1천만원
    base_currency: str = "KRW"
    timezone: str = "Asia/Seoul"
    db_path: str = "data/my_auto_stock.db"
    risk: RiskConfig = field(default_factory=RiskConfig)
    kis_app_key: str | None = None
    kis_app_secret: str | None = None
    notify_webhook_url: str | None = None

    @classmethod
    def from_env(cls) -> "AppConfig":
        """환경변수에서 설정을 읽어 AppConfig를 생성한다."""
        mode = os.getenv("TRADING_MODE", "paper")
        if mode not in ("paper", "live"):
            raise ValueError(f"Invalid TRADING_MODE: {mode}")

        return cls(
            mode=mode,  # type: ignore[arg-type]
            initial_cash=float(os.getenv("INITIAL_CASH", "10000000")),
            db_path=os.getenv("DB_PATH", "data/my_auto_stock.db"),
            kis_app_key=os.getenv("KIS_APP_KEY"),
            kis_app_secret=os.getenv("KIS_APP_SECRET"),
            notify_webhook_url=os.getenv("NOTIFY_WEBHOOK_URL"),
        )
