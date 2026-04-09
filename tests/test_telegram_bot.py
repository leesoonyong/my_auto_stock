"""텔레그램 봇 단위 테스트 (HTTP 모킹)."""

from __future__ import annotations

from typing import Any

import pytest

from my_auto_stock.bot.telegram_bot import TelegramBot, TradingBot
from my_auto_stock.config import AppConfig, RiskConfig, TelegramConfig
from my_auto_stock.execution.paper_broker import PaperBroker
from my_auto_stock.screener.conditions import AndCondition, PriceAboveSMA
from my_auto_stock.screener.engine import Screener


class FakeHttp:
    """Telegram API 를 모킹하는 페이크 HTTP 클라이언트."""

    def __init__(self) -> None:
        self.updates: list[dict[str, Any]] = []
        self.posted: list[tuple[str, dict[str, Any]]] = []

    def queue_message(self, chat_id: str, text: str, update_id: int = 1) -> None:
        self.updates.append(
            {
                "update_id": update_id,
                "message": {"chat": {"id": chat_id}, "text": text},
            }
        )

    def get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        result = list(self.updates)
        self.updates.clear()
        return {"result": result}

    def post(self, url: str, data: dict[str, Any]) -> dict[str, Any]:
        self.posted.append((url, data))
        return {"ok": True}


@pytest.fixture
def fake_http() -> FakeHttp:
    return FakeHttp()


@pytest.fixture
def config() -> AppConfig:
    return AppConfig(
        mode="paper",
        initial_cash=10_000_000,
        risk=RiskConfig(
            max_positions=5,
            max_position_pct=0.20,
            stop_loss_pct=0.03,
        ),
        telegram=TelegramConfig(bot_token="fake-token", chat_id="123"),
    )


@pytest.fixture
def trading_bot(config: AppConfig, fake_http: FakeHttp) -> TradingBot:
    telegram = TelegramBot(bot_token="fake-token", chat_id="123", http=fake_http)
    screener = Screener(name="test", condition=PriceAboveSMA(period=5))
    broker = PaperBroker()
    return TradingBot(
        config=config,
        screeners=[screener],
        watchlist=["005930", "000660"],
        telegram=telegram,
        broker=broker,
    )


def test_live_mode_rejects_trading_bot(config: AppConfig, fake_http: FakeHttp):
    live_config = AppConfig(
        mode="live",
        telegram=TelegramConfig(bot_token="x", chat_id="1"),
        live_trading_enabled=True,
    )
    telegram = TelegramBot(bot_token="x", chat_id="1", http=fake_http)
    with pytest.raises(RuntimeError, match="paper"):
        TradingBot(
            config=live_config,
            screeners=[],
            watchlist=[],
            telegram=telegram,
        )


def test_buy_command_executes_order(trading_bot: TradingBot):
    reply = trading_bot.cmd_buy(["005930", "70000", "10"])
    assert "매수 체결" in reply
    assert trading_bot.portfolio.get("005930") is not None
    assert trading_bot.portfolio.positions["005930"].quantity == 10


def test_buy_command_rejected_when_max_positions(trading_bot: TradingBot):
    trading_bot.cmd_buy(["AAA", "100000", "1"])
    trading_bot.cmd_buy(["BBB", "100000", "1"])
    trading_bot.cmd_buy(["CCC", "100000", "1"])
    trading_bot.cmd_buy(["DDD", "100000", "1"])
    trading_bot.cmd_buy(["EEE", "100000", "1"])
    reply = trading_bot.cmd_buy(["FFF", "100000", "1"])
    assert "max positions" in reply
    assert trading_bot.portfolio.position_count == 5


def test_buy_command_invalid_args(trading_bot: TradingBot):
    assert "사용법" in trading_bot.cmd_buy(["005930"])
    assert "숫자" in trading_bot.cmd_buy(["005930", "abc"])


def test_sell_command_rejected_without_position(trading_bot: TradingBot):
    reply = trading_bot.cmd_sell(["005930"])
    assert "보유하지 않은" in reply


def test_sell_command_sells_full_position(trading_bot: TradingBot):
    trading_bot.cmd_buy(["005930", "70000", "10"])
    reply = trading_bot.cmd_sell(["005930"])
    assert "매도 체결" in reply
    assert trading_bot.portfolio.position_count == 0


def test_positions_and_equity_commands(trading_bot: TradingBot):
    assert "없습니다" in trading_bot.cmd_positions([])
    trading_bot.cmd_buy(["005930", "70000", "10"])
    assert "005930" in trading_bot.cmd_positions([])
    assert "총자산" in trading_bot.cmd_equity([])


def test_auto_stop_loss_at_minus_3pct(trading_bot: TradingBot):
    # 매수 후 현재가를 -4% 로 떨어뜨려 손절 트리거
    trading_bot.cmd_buy(["005930", "70000", "10"])
    messages = trading_bot.check_stop_loss(prices={"005930": 67_000})
    assert len(messages) == 1
    assert "STOP_LOSS" in messages[0]
    assert trading_bot.portfolio.get("005930") is None


def test_no_stop_loss_when_drop_under_threshold(trading_bot: TradingBot):
    trading_bot.cmd_buy(["005930", "70000", "10"])
    messages = trading_bot.check_stop_loss(prices={"005930": 69_000})  # -1.4%
    assert messages == []
    assert trading_bot.portfolio.get("005930") is not None


def test_telegram_bot_rejects_foreign_chat_id(fake_http: FakeHttp):
    bot = TelegramBot(bot_token="t", chat_id="123", http=fake_http)
    bot.register("help", lambda args: "ok")
    fake_http.queue_message(chat_id="999", text="/help", update_id=1)
    bot.poll_once()
    # 외부 chat_id 는 처리되지 않음
    assert bot.state.processed_messages == []


def test_telegram_bot_parses_slash_command(fake_http: FakeHttp):
    bot = TelegramBot(bot_token="t", chat_id="123", http=fake_http)
    captured: list[list[str]] = []
    bot.register("buy", lambda args: captured.append(args) or "done")
    fake_http.queue_message(chat_id="123", text="/buy 005930 70000 10", update_id=1)
    bot.poll_once()
    assert captured == [["005930", "70000", "10"]]


def test_telegram_bot_parses_natural_korean(fake_http: FakeHttp):
    bot = TelegramBot(bot_token="t", chat_id="123", http=fake_http)
    captured: list[list[str]] = []
    bot.register("buy", lambda args: captured.append(args) or "done")
    fake_http.queue_message(chat_id="123", text="005930 70000 매수", update_id=2)
    bot.poll_once()
    assert captured == [["005930", "70000"]]


def test_telegram_bot_unknown_command_reply(fake_http: FakeHttp):
    bot = TelegramBot(bot_token="t", chat_id="123", http=fake_http)
    fake_http.queue_message(chat_id="123", text="/whatever", update_id=3)
    bot.poll_once()
    # unknown 명령도 send 를 호출해 응답
    assert any("알 수 없는" in data.get("text", "") for _, data in fake_http.posted)
