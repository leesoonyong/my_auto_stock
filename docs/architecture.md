# Architecture: my_auto_stock

> **Author**: Winston (Architect)
> **Version**: 0.1.0
> **Status**: Draft

## 1. 시스템 컨텍스트

```
┌──────────────┐    ┌────────────────────┐    ┌──────────────┐
│  KIS OpenAPI │◀──▶│   my_auto_stock    │───▶│  Slack/TG    │
│ (시세/주문)  │    │  (Trading Engine)  │    │  (알림)      │
└──────────────┘    └────────┬───────────┘    └──────────────┘
                             │
                             ▼
                      ┌─────────────┐
                      │   SQLite    │
                      │ (시세/주문) │
                      └─────────────┘
```

## 2. Layered Architecture

```
┌────────────────────────────────────────────────────┐
│  Presentation Layer                                │
│   - cli.py (Typer/Click 기반 CLI)                  │
├────────────────────────────────────────────────────┤
│  Application Layer                                 │
│   - TradingEngine (Orchestrator)                   │
│   - BacktestRunner                                 │
├────────────────────────────────────────────────────┤
│  Domain Layer                                      │
│   - Strategy (SMA, RSI, ...)                       │
│   - RiskManager                                    │
│   - Portfolio                                      │
│   - Order, Position, Signal (Value Objects)        │
├────────────────────────────────────────────────────┤
│  Infrastructure Layer                              │
│   - KISBrokerClient (REST/WebSocket)               │
│   - MarketDataRepository (SQLite)                  │
│   - OrderRepository                                │
│   - Notifier (Slack/Telegram)                      │
└────────────────────────────────────────────────────┘
```

## 3. 핵심 컴포넌트

### 3.1 Market Data Collector
- **책임**: 시세 수집/저장
- **입력**: 종목 코드 리스트, 주기
- **출력**: OHLCV DataFrame, DB 저장

### 3.2 Strategy Engine
- **책임**: 시세 → 매매 신호 변환
- **인터페이스**: `Strategy.generate_signals(df) -> List[Signal]`
- **확장**: 새 전략은 `BaseStrategy` 상속

### 3.3 Risk Manager
- **책임**: 신호 → 검증된 주문 의사결정
- **규칙**:
  - 단일 종목 max 10%
  - 일 최대 손실 -3% 도달 시 신규 매수 차단
  - 보유 종목 -5% → 손절
  - 보유 종목 +10% → 익절

### 3.4 Order Executor
- **책임**: 의사결정 → 브로커 주문
- **모드**: paper(시뮬레이션) / live(KIS)
- **멱등성**: client_order_id로 중복 방지

### 3.5 Portfolio Manager
- **책임**: 보유 포지션, 현금, 손익 추적
- **상태**: in-memory + DB 백업

### 3.6 Backtest Engine
- **책임**: 과거 데이터에 전략 적용 → 성과 분석
- **리포트**: 누적 수익률, MDD, Sharpe, Win Rate

### 3.7 Notifier
- **책임**: 주요 이벤트(주문, 손실) 외부 통지
- **채널**: Slack Webhook, Telegram Bot

## 4. 데이터 모델

### Signal
```python
@dataclass
class Signal:
    symbol: str
    side: Literal["BUY", "SELL"]
    strength: float          # 0.0 ~ 1.0
    price: float
    timestamp: datetime
    strategy: str
```

### Order
```python
@dataclass
class Order:
    client_order_id: str    # 멱등키
    symbol: str
    side: Literal["BUY", "SELL"]
    quantity: int
    price: float
    order_type: Literal["MARKET", "LIMIT"]
    status: Literal["PENDING", "FILLED", "REJECTED", "CANCELED"]
    created_at: datetime
```

### Position
```python
@dataclass
class Position:
    symbol: str
    quantity: int
    avg_price: float
    current_price: float
    unrealized_pnl: float
```

## 5. Data Flow

```
[Scheduler] ─▶ [DataCollector] ─▶ [Strategy] ─▶ [Signal]
                                                    │
                                                    ▼
                                            [RiskManager]
                                                    │
                                                    ▼
                                              [OrderExecutor]
                                              ┌─────┴─────┐
                                              ▼           ▼
                                          [Broker]    [Notifier]
                                              │
                                              ▼
                                        [Portfolio]
```

## 6. 기술 스택

| 영역 | 선택 | 이유 |
| --- | --- | --- |
| 언어 | Python 3.11+ | 데이터/금융 라이브러리 풍부 |
| CLI | Typer | 타입 힌트 친화 |
| 데이터 | pandas, numpy | 표준 |
| HTTP | httpx | async 지원 |
| DB | SQLite + SQLModel | MVP 단순성 |
| 테스트 | pytest, pytest-asyncio | 표준 |
| 포맷터 | ruff, black | 빠르고 일관성 |
| 로깅 | structlog | 구조화 JSON 로그 |

## 7. 디렉터리 구조

```
my_auto_stock/
├── .bmad-core/             # BMAD 프레임워크
├── docs/                   # PRD, Architecture, Stories
│   ├── prd.md
│   ├── architecture.md
│   ├── architecture/       # 분할된 아키텍처
│   ├── epics/
│   ├── stories/
│   └── qa/
├── src/my_auto_stock/
│   ├── __init__.py
│   ├── cli.py              # CLI 진입점
│   ├── config.py           # 설정 로더
│   ├── engine.py           # TradingEngine
│   ├── domain/
│   │   ├── signal.py
│   │   ├── order.py
│   │   ├── position.py
│   │   └── portfolio.py
│   ├── data/
│   │   ├── collector.py
│   │   └── repository.py
│   ├── strategy/
│   │   ├── base.py
│   │   ├── sma_cross.py
│   │   └── rsi.py
│   ├── risk/
│   │   └── manager.py
│   ├── execution/
│   │   ├── broker.py       # 추상
│   │   ├── paper_broker.py
│   │   └── kis_broker.py
│   ├── backtest/
│   │   ├── engine.py
│   │   └── metrics.py
│   └── notify/
│       └── notifier.py
├── tests/
│   ├── test_strategy.py
│   ├── test_risk.py
│   └── test_backtest.py
├── requirements.txt
├── pyproject.toml
└── README.md
```

## 8. 보안 / 운영

- API Key: `.env` 파일 (gitignore) 또는 OS keyring
- 라이브 모드는 `LIVE_TRADING_ENABLED=true` 환경변수 필수
- 모든 주문 로그 영구 보관 (감사)
- 비정상 주문량 감지 시 자동 KILL SWITCH
