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
    """리스크 한도 설정.

    사용자 요구사항:
        - 매수가 기준 -3% 이상 하락 시 자동 손절
        - 보유 종목 최대 5개
    """

    max_position_pct: float = 0.20        # 단일 종목 최대 비중 (5종목 * 20% = 100%)
    max_daily_loss_pct: float = 0.05      # 일 최대 손실
    stop_loss_pct: float = 0.03           # 손절 -3% (사용자 요구)
    take_profit_pct: float = 0.10         # 익절 +10%
    max_positions: int = 5                # 동시 보유 최대 종목 수 (사용자 요구)


@dataclass(frozen=True)
class TelegramConfig:
    """텔레그램 봇 설정."""

    bot_token: str | None = None
    chat_id: str | None = None
    poll_interval: float = 2.0
    scan_interval_sec: int = 300          # 5분마다 검색식 스캔

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)


@dataclass(frozen=True)
class AppConfig:
    """전역 설정."""

    mode: TradingMode = "paper"
    initial_cash: float = 10_000_000.0    # 모의투자 가상 시드 1천만원
    base_currency: str = "KRW"
    timezone: str = "Asia/Seoul"
    db_path: str = "data/my_auto_stock.db"
    risk: RiskConfig = field(default_factory=RiskConfig)
    telegram: TelegramConfig = field(default_factory=TelegramConfig)
    kis_app_key: str | None = None
    kis_app_secret: str | None = None
    live_trading_enabled: bool = False    # 안전장치: 명시적으로 true 설정해야 라이브 전환

    @classmethod
    def from_env(cls) -> "AppConfig":
        """환경변수에서 설정을 읽어 AppConfig를 생성한다."""
        mode = os.getenv("TRADING_MODE", "paper")
        if mode not in ("paper", "live"):
            raise ValueError(f"Invalid TRADING_MODE: {mode}")

        live_enabled = os.getenv("LIVE_TRADING_ENABLED", "false").lower() == "true"

        # 안전장치: live 모드는 LIVE_TRADING_ENABLED=true 가 필수
        if mode == "live" and not live_enabled:
            raise RuntimeError(
                "TRADING_MODE=live 이지만 LIVE_TRADING_ENABLED=true 가 아닙니다. "
                "안전을 위해 paper 모드만 허용합니다."
            )

        telegram = TelegramConfig(
            bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
            chat_id=os.getenv("TELEGRAM_CHAT_ID"),
            scan_interval_sec=int(os.getenv("SCAN_INTERVAL_SEC", "300")),
        )

        return cls(
            mode=mode,  # type: ignore[arg-type]
            initial_cash=float(os.getenv("INITIAL_CASH", "10000000")),
            db_path=os.getenv("DB_PATH", "data/my_auto_stock.db"),
            telegram=telegram,
            kis_app_key=os.getenv("KIS_APP_KEY"),
            kis_app_secret=os.getenv("KIS_APP_SECRET"),
            live_trading_enabled=live_enabled,
        )
