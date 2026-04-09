"""텔레그램 양방향 봇.

- Outbound: 검색식 매칭 결과를 푸시
- Inbound: /buy, /sell, /positions, /equity, /scan, /help 명령 처리

보안:
    - chat_id 화이트리스트로 외부 사용자 명령 차단
    - 모의투자(paper) 모드에서만 매수/매도 명령 허용
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from my_auto_stock.config import AppConfig
from my_auto_stock.data.collector import MarketDataCollector
from my_auto_stock.domain.order import Order
from my_auto_stock.domain.portfolio import Portfolio
from my_auto_stock.execution.paper_broker import PaperBroker
from my_auto_stock.notify.telegram import HttpClient, TelegramNotifier, UrllibHttpClient
from my_auto_stock.risk.manager import RiskManager
from my_auto_stock.screener.engine import Screener

CommandHandler = Callable[[list[str]], str]


@dataclass
class BotState:
    """봇의 런타임 상태."""

    last_update_id: int = 0
    last_scan_at: float = 0.0
    processed_messages: list[str] = field(default_factory=list)


class TelegramBot:
    """Telegram Bot API 장기 폴링(long-polling) 래퍼.

    명령을 등록하고 `poll_once()`로 메시지를 처리한다.
    `run()`은 무한 루프(또는 max_iterations 만큼) 실행.
    """

    API_BASE = "https://api.telegram.org"
    COMMAND_RE = re.compile(r"^/(?P<cmd>[a-zA-Z_]+)(?:\s+(?P<args>.*))?$")

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        http: HttpClient | None = None,
    ) -> None:
        self.bot_token = bot_token
        self.chat_id = str(chat_id)
        self.http = http or UrllibHttpClient()
        self.handlers: dict[str, CommandHandler] = {}
        self.state = BotState()
        self.notifier = TelegramNotifier(bot_token, chat_id, http=self.http)

    def register(self, command: str, handler: CommandHandler) -> None:
        self.handlers[command] = handler

    def send(self, text: str) -> None:
        self.notifier.send("", text)

    def _get_updates(self) -> list[dict[str, Any]]:
        url = f"{self.API_BASE}/bot{self.bot_token}/getUpdates"
        params = {"offset": self.state.last_update_id + 1, "timeout": 0}
        resp = self.http.get(url, params)
        return resp.get("result", [])

    def _parse_command(self, text: str) -> tuple[str, list[str]] | None:
        text = text.strip()
        match = self.COMMAND_RE.match(text)
        if match:
            cmd = match.group("cmd").lower()
            args = match.group("args")
            return cmd, args.split() if args else []

        # 자연어 지원: "005930 70000 매수" / "005930 매도"
        parts = text.split()
        if len(parts) >= 2 and parts[-1] in ("매수", "매수해줘"):
            # 005930 70000 매수 → /buy 005930 70000
            return "buy", parts[:-1]
        if len(parts) >= 1 and parts[-1] in ("매도", "매도해줘"):
            return "sell", parts[:-1]
        return None

    def handle_update(self, update: dict[str, Any]) -> str | None:
        """단일 update 처리. 응답 메시지를 반환."""
        self.state.last_update_id = max(
            self.state.last_update_id, update.get("update_id", 0)
        )
        message = update.get("message") or {}
        chat = message.get("chat") or {}
        text = message.get("text") or ""

        # chat_id 화이트리스트
        if str(chat.get("id")) != self.chat_id:
            return None

        parsed = self._parse_command(text)
        if parsed is None:
            return None

        cmd, args = parsed
        self.state.processed_messages.append(f"{cmd} {args}")
        handler = self.handlers.get(cmd)
        if handler is None:
            reply = f"알 수 없는 명령: /{cmd}\n/help 로 명령 목록 확인"
        else:
            try:
                reply = handler(args)
            except Exception as exc:  # noqa: BLE001
                reply = f"⚠️ 에러: {exc}"

        self.send(reply)
        return reply

    def poll_once(self) -> int:
        """한 번만 폴링하여 처리한 update 개수를 반환."""
        updates = self._get_updates()
        for update in updates:
            self.handle_update(update)
        return len(updates)

    def run(self, poll_interval: float = 2.0, max_iterations: int | None = None) -> None:
        iterations = 0
        while max_iterations is None or iterations < max_iterations:
            try:
                self.poll_once()
            except Exception as exc:  # noqa: BLE001
                # 네트워크 오류는 무시하고 재시도
                print(f"[bot] poll error: {exc}")
            time.sleep(poll_interval)
            iterations += 1


class TradingBot:
    """TelegramBot + Portfolio + Broker + Screener 오케스트레이터.

    모의투자 모드에서만 동작한다 (안전장치).
    """

    def __init__(
        self,
        config: AppConfig,
        screeners: list[Screener],
        watchlist: list[str],
        telegram: TelegramBot,
        collector: MarketDataCollector | None = None,
        broker: PaperBroker | None = None,
    ) -> None:
        if config.mode != "paper":
            raise RuntimeError(
                "TradingBot은 모의투자(paper) 모드에서만 실행 가능합니다. "
                "안전장치: config.mode != 'paper'"
            )
        self.config = config
        self.screeners = screeners
        self.watchlist = watchlist
        self.telegram = telegram
        self.collector = collector or MarketDataCollector()
        self.broker = broker or PaperBroker()
        self.portfolio = Portfolio(cash=config.initial_cash)
        self.risk = RiskManager(config.risk)
        self._register_commands()

    # -------- 명령 핸들러 --------

    def _register_commands(self) -> None:
        self.telegram.register("help", self.cmd_help)
        self.telegram.register("buy", self.cmd_buy)
        self.telegram.register("sell", self.cmd_sell)
        self.telegram.register("positions", self.cmd_positions)
        self.telegram.register("equity", self.cmd_equity)
        self.telegram.register("scan", self.cmd_scan)
        self.telegram.register("start", self.cmd_help)

    def cmd_help(self, args: list[str]) -> str:
        return (
            "🤖 *my_auto_stock 모의투자 봇*\n\n"
            "/buy <종목> <가격> [수량] - 매수 주문\n"
            "/sell <종목> - 보유 전량 매도\n"
            "/positions - 보유 종목 조회\n"
            "/equity - 총 자산 조회\n"
            "/scan - 즉시 검색식 실행\n"
            "/help - 이 도움말\n\n"
            "자연어: `005930 70000 매수` / `005930 매도` 도 지원"
        )

    def cmd_buy(self, args: list[str]) -> str:
        if len(args) < 2:
            return "사용법: /buy <종목코드> <가격> [수량]"
        symbol = args[0]
        try:
            price = float(args[1].replace(",", ""))
            requested_qty = int(args[2]) if len(args) >= 3 else None
        except ValueError:
            return "가격/수량은 숫자여야 합니다."

        decision = self.risk.evaluate_manual_buy(
            symbol, price, self.portfolio, quantity=requested_qty
        )
        if decision.action != "APPROVE":
            return f"❌ 매수 거부: {decision.reason}"

        self.broker.set_quote(symbol, price)
        order = Order(
            symbol=symbol, side="BUY", quantity=decision.quantity, price=price
        )
        filled = self.broker.submit(order)
        self.portfolio.buy(symbol, filled.filled_quantity, filled.avg_fill_price)

        return (
            f"✅ *매수 체결*\n"
            f"  {symbol} {filled.filled_quantity}주 @ {filled.avg_fill_price:,.0f}\n"
            f"  명목: {filled.filled_quantity * filled.avg_fill_price:,.0f}원\n"
            f"  잔여 현금: {self.portfolio.cash:,.0f}원\n"
            f"  ⛔ 자동 손절: 매수가 {filled.avg_fill_price:,.0f} 기준 "
            f"-{self.config.risk.stop_loss_pct:.0%}"
        )

    def cmd_sell(self, args: list[str]) -> str:
        if len(args) < 1:
            return "사용법: /sell <종목코드>"
        symbol = args[0]
        pos = self.portfolio.get(symbol)
        if not pos:
            return f"❌ 보유하지 않은 종목: {symbol}"

        price = self.broker.get_quote(symbol) if symbol in self.broker._quotes else pos.current_price or pos.avg_price  # noqa: SLF001
        order = Order(symbol=symbol, side="SELL", quantity=pos.quantity, price=price)
        filled = self.broker.submit(order)
        realized = self.portfolio.sell(symbol, filled.filled_quantity, filled.avg_fill_price)
        return (
            f"✅ *매도 체결*\n"
            f"  {symbol} {filled.filled_quantity}주 @ {filled.avg_fill_price:,.0f}\n"
            f"  실현손익: {realized:,.0f}원\n"
            f"  잔여 현금: {self.portfolio.cash:,.0f}원"
        )

    def cmd_positions(self, args: list[str]) -> str:
        if not self.portfolio.positions:
            return "보유 종목이 없습니다."
        lines = ["📊 *보유 종목*"]
        for pos in self.portfolio.positions.values():
            pnl_pct = pos.unrealized_pnl_pct
            lines.append(
                f"  {pos.symbol}: {pos.quantity}주 @ {pos.avg_price:,.0f} "
                f"(현재 {pos.current_price:,.0f}, {pnl_pct:+.2%})"
            )
        lines.append(f"  총 {self.portfolio.position_count}/{self.config.risk.max_positions}")
        return "\n".join(lines)

    def cmd_equity(self, args: list[str]) -> str:
        return (
            f"💰 *자산 현황*\n"
            f"  현금: {self.portfolio.cash:,.0f}원\n"
            f"  주식평가: {self.portfolio.equity - self.portfolio.cash:,.0f}원\n"
            f"  총자산: {self.portfolio.equity:,.0f}원\n"
            f"  실현손익: {self.portfolio.realized_pnl:,.0f}원"
        )

    def cmd_scan(self, args: list[str]) -> str:
        matches = self.run_screeners()
        if not matches:
            return "🔍 매칭된 종목 없음"
        return "\n\n".join(m.to_message() for m in matches)

    # -------- 스크리닝 + 자동 손절 루프 --------

    def run_screeners(self) -> list:
        """등록된 검색식을 watchlist 에 적용하고 결과를 반환한다."""
        symbol_bars = self.collector.fetch_many(self.watchlist)
        results = []
        for screener in self.screeners:
            results.extend(screener.scan(symbol_bars))
        return results

    def check_stop_loss(self, prices: dict[str, float] | None = None) -> list[str]:
        """보유 종목의 손절/익절을 확인하고 자동 매도.

        Args:
            prices: 외부에서 주입한 시세. None 이면 collector 로 조회.

        Returns:
            체결된 주문의 로그 메시지 리스트.
        """
        messages: list[str] = []
        # 시세 갱신
        if self.portfolio.positions:
            if prices is None:
                prices = {
                    sym: self.collector.fetch_quote(sym)
                    for sym in self.portfolio.positions
                }
            self.portfolio.mark_to_market(prices)
            for sym, price in prices.items():
                self.broker.set_quote(sym, price)

        for symbol, reason in self.risk.force_exit_signals(self.portfolio):
            pos = self.portfolio.get(symbol)
            if not pos:
                continue
            price = self.broker.get_quote(symbol)
            order = Order(
                symbol=symbol, side="SELL", quantity=pos.quantity, price=price
            )
            filled = self.broker.submit(order)
            realized = self.portfolio.sell(
                symbol, filled.filled_quantity, filled.avg_fill_price
            )
            msg = (
                f"🛑 *자동 {reason}*\n"
                f"  {symbol} {filled.filled_quantity}주 @ {filled.avg_fill_price:,.0f}\n"
                f"  실현손익: {realized:,.0f}원"
            )
            messages.append(msg)
            self.telegram.send(msg)
        return messages

    def tick(self) -> None:
        """단일 주기: 손절 체크 → 검색식 실행 → 알림."""
        self.check_stop_loss()

        now = time.time()
        if now - self.telegram.state.last_scan_at < self.config.telegram.scan_interval_sec:
            return
        self.telegram.state.last_scan_at = now

        matches = self.run_screeners()
        for match in matches:
            self.telegram.send(match.to_message())
