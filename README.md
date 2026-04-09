# my_auto_stock

> 한국 주식 자동매매 시스템 — **BMAD-METHOD** 기반 설계 및 구현

[![python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![status](https://img.shields.io/badge/status-MVP-yellow)]()
[![method](https://img.shields.io/badge/method-BMAD-purple)]()

`my_auto_stock`은 KOSPI/KOSDAQ을 대상으로 하는 규칙 기반 자동매매 시스템입니다.
**BMAD-METHOD**(Breakthrough Method of Agile AI-Driven Development)를 적용해
AI 에이전트(Analyst → PM → Architect → SM → Dev → QA)가 협업하여 설계/개발/검증합니다.

---

## 1. BMAD-METHOD 통합

본 프로젝트는 BMAD-METHOD의 표준 디렉터리/워크플로우를 따릅니다.

```
.bmad-core/
├── core-config.yaml        # 프로젝트 설정 + 도메인(trading) 설정
├── agents/                 # AI 에이전트 정의
│   ├── analyst.md          # Mary  - 시장/요구사항 분석
│   ├── pm.md               # John  - PRD 작성
│   ├── architect.md        # Winston - 시스템 설계
│   ├── dev.md              # James - 코드 구현
│   └── qa.md               # Quinn - 품질 게이트
└── workflows/
    └── greenfield-fullstack.yaml
```

### 워크플로우

```
[Analyst] → project-brief.md
    ↓
[PM]      → prd.md
    ↓
[Architect] → architecture.md ─┬─ coding-standards.md
                                ├─ tech-stack.md
                                └─ source-tree.md
    ↓
[SM] → docs/stories/{epic}.{story}.md
    ↓
[Dev] → src/ + tests/
    ↓
[QA] → docs/qa/gates/{story}.yml  (PASS / CONCERNS / FAIL)
```

산출물은 모두 `docs/` 하위에 보관됩니다.

---

## 2. 시스템 아키텍처

```
┌────────────────────────────────────────────────────┐
│  Presentation        :  CLI (python -m my_auto_stock)
├────────────────────────────────────────────────────┤
│  Application         :  TradingEngine, BacktestRunner
├────────────────────────────────────────────────────┤
│  Domain              :  Strategy, RiskManager, Portfolio
├────────────────────────────────────────────────────┤
│  Infrastructure      :  KIS Broker, SQLite, Notifier
└────────────────────────────────────────────────────┘
```

핵심 컴포넌트는 [docs/architecture.md](docs/architecture.md) 참조.

---

## 3. 빠른 시작

### 설치

```bash
git clone <repo>
cd my_auto_stock
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env   # 키는 비워둬도 paper 모드 동작
```

### 정보 확인

```bash
python -m my_auto_stock info
```

### 백테스트

```bash
python -m my_auto_stock backtest --strategy sma_cross --days 200
python -m my_auto_stock backtest --strategy rsi --days 200
```

### 페이퍼 트레이딩 (1 사이클)

```bash
python -m my_auto_stock run --strategy sma_cross --symbols 005930 000660
```

### 검색식 스캔

```bash
python -m my_auto_stock scan --symbols 005930 000660 035720 207940
```

### 텔레그램 모의투자 봇

```bash
export TELEGRAM_BOT_TOKEN="123456:abc..."
export TELEGRAM_CHAT_ID="12345678"
python -m my_auto_stock bot --symbols 005930 000660 035720
```

### 테스트

```bash
pytest
```

---

## 🤖 텔레그램 모의투자 봇 사용 흐름

본 프로젝트의 핵심 시나리오는 다음과 같습니다 (모의투자 전용, 가상 시드 사용):

```
1. [검색식 매칭]  시스템이 5분마다 감시 종목을 스캔
         ↓
2. [알림]        📈 [상승 모멘텀] 005930 매칭 (현재가 72,500원)
         ↓
3. [사용자]      텔레그램에 "005930 70000 매수" 입력
         ↓
4. [매수]        ✅ 매수 체결: 005930 28주 @ 70,000
                  ⛔ 자동 손절: 매수가 70,000 기준 -3%
         ↓
5. [자동 손절]    주가 67,900원 (-3%) 도달 시
                  🛑 자동 STOP_LOSS: 005930 28주 @ 67,900
                  실현손익: -58,800원
```

### 봇 명령어

| 명령 | 예시 | 설명 |
| --- | --- | --- |
| `/buy` | `/buy 005930 70000 10` | 매수 (종목/가격/수량) |
| 자연어 | `005930 70000 매수` | 위와 동일 |
| `/sell` | `/sell 005930` | 보유 전량 매도 |
| `/positions` | `/positions` | 보유 종목 조회 |
| `/equity` | `/equity` | 총 자산 조회 |
| `/scan` | `/scan` | 즉시 검색식 실행 |
| `/help` | `/help` | 도움말 |

### 안전장치

| 규칙 | 기본값 | 조정 위치 |
| --- | --- | --- |
| **모의투자 강제** | paper 모드만 허용 | `config.py` |
| **자동 손절** | 매수가 -3% | `RiskConfig.stop_loss_pct` |
| **최대 보유 종목** | 5개 | `RiskConfig.max_positions` |
| **단일 종목 비중** | 20% | `RiskConfig.max_position_pct` |
| **chat_id 화이트리스트** | 등록된 사용자만 | `TelegramBot` |
| **가상 시드** | 1,000만원 | `INITIAL_CASH` 환경변수 |

---

## 🔍 검색식(Screener) 커스터마이징

`src/my_auto_stock/screener/conditions.py` 의 조건을 조합하여 나만의 검색식을 만들 수 있습니다.

```python
from my_auto_stock.screener import (
    Screener, AndCondition,
    PriceAboveSMA, VolumeSurge, RSIBetween, PriceChangePct,
)

my_screener = Screener(
    name="거래량 터진 돌파 종목",
    condition=(
        PriceAboveSMA(period=20)
        & VolumeSurge(period=20, multiplier=2.0)
        & PriceChangePct(min_pct=0.03, max_pct=0.15)
        & RSIBetween(period=14, min_rsi=40, max_rsi=75)
    ),
)

results = my_screener.scan(symbol_bars)
for r in results:
    print(r.to_message())
```

제공되는 기본 조건:
- `PriceAboveSMA(period)` — 현재가가 N일 이평선 위
- `PriceChangePct(min_pct, max_pct)` — 전일 대비 변동률 범위
- `VolumeSurge(period, multiplier)` — 거래량 급증
- `RSIBetween(period, min_rsi, max_rsi)` — RSI 구간
- `AndCondition`, `OrCondition` — 조합 (또는 `&`, `|` 연산자)

---

## 4. 디렉터리 구조

```
my_auto_stock/
├── .bmad-core/              # BMAD-METHOD 프레임워크
├── docs/                    # PRD / 아키텍처 / 스토리 / QA 게이트
├── src/my_auto_stock/
│   ├── cli.py               # CLI 진입점 (info/run/backtest/scan/bot)
│   ├── engine.py            # TradingEngine 오케스트레이터
│   ├── config.py            # 설정 (env) + TelegramConfig + RiskConfig
│   ├── domain/              # Signal, Order, Position, Portfolio
│   ├── data/                # MarketDataCollector
│   ├── strategy/            # SMACross, RSI, BaseStrategy
│   ├── screener/            # 검색식 엔진 (Condition, Screener)
│   ├── risk/                # RiskManager (손절/포지션 한도)
│   ├── execution/           # BrokerClient, PaperBroker
│   ├── backtest/            # BacktestEngine, metrics
│   ├── bot/                 # TelegramBot, TradingBot (모의투자)
│   └── notify/              # Notifier, TelegramNotifier
└── tests/                   # pytest 단위/통합 테스트
```

---

## 5. 핵심 설계 원칙

| 원칙 | 적용 |
| --- | --- |
| 관심사의 분리 | Layered Architecture (Domain ↔ Infra) |
| 단일 책임 | Strategy/Risk/Executor 분리 |
| 멱등성 | `client_order_id`로 중복 주문 방지 |
| 안전장치 | `LIVE_TRADING_ENABLED` 플래그, 손절/익절 강제 |
| 검증 가능성 | 모든 전략은 백테스트 후 라이브 전환 |
| 보안 | API Key는 환경변수, gitignore된 `.env` |

---

## 6. 리스크 매니저 규칙

| 규칙 | 기본값 |
| --- | --- |
| 단일 종목 최대 비중 | 20% |
| 동시 보유 종목 수 | **5개** |
| 일일 최대 손실 | -5% (도달 시 신규 매수 차단) |
| 손절 | **-3%** (매수가 기준, 자동 매도) |
| 익절 | +10% |

`src/my_auto_stock/config.py`의 `RiskConfig`에서 조정 가능합니다.

---

## 7. 다음 단계 (Roadmap)

- [ ] **Story 1.2**: KIS OpenAPI 실제 클라이언트
- [ ] **Story 1.3**: 실시간 시세 WebSocket
- [ ] **Story 1.4**: SQLite 영속화 계층
- [ ] **Epic 4**: 스케줄러 + Slack/Telegram 알림
- [ ] Web Dashboard (FastAPI + React)
- [ ] ML 기반 전략

---

## 8. 면책 조항

본 소프트웨어는 교육 및 연구 목적으로 제공됩니다. 실거래로 인한
**모든 손실의 책임은 사용자 본인에게 있습니다**. 라이브 모드 활성화 전
반드시 모의 환경에서 충분히 검증하세요.
