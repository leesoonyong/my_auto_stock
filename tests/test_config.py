"""AppConfig 환경변수 로딩 테스트."""

import pytest

from my_auto_stock.config import AppConfig


def test_default_mode_is_paper(monkeypatch):
    monkeypatch.delenv("TRADING_MODE", raising=False)
    monkeypatch.delenv("LIVE_TRADING_ENABLED", raising=False)
    cfg = AppConfig.from_env()
    assert cfg.mode == "paper"
    assert cfg.live_trading_enabled is False


def test_live_mode_requires_explicit_flag(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.delenv("LIVE_TRADING_ENABLED", raising=False)
    with pytest.raises(RuntimeError, match="LIVE_TRADING_ENABLED"):
        AppConfig.from_env()


def test_live_mode_allowed_with_flag(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_TRADING_ENABLED", "true")
    cfg = AppConfig.from_env()
    assert cfg.mode == "live"
    assert cfg.live_trading_enabled is True


def test_telegram_config_from_env(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "abc:def")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    cfg = AppConfig.from_env()
    assert cfg.telegram.bot_token == "abc:def"
    assert cfg.telegram.chat_id == "12345"
    assert cfg.telegram.is_configured is True


def test_invalid_mode_raises(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "real")
    with pytest.raises(ValueError, match="Invalid TRADING_MODE"):
        AppConfig.from_env()
