# Source Tree

```
my_auto_stock/
├── .bmad-core/                    # BMAD-METHOD 프레임워크
│   ├── core-config.yaml
│   ├── agents/                    # AI 에이전트 정의
│   └── workflows/
├── docs/                          # 기획/설계 산출물
│   ├── project-brief.md
│   ├── prd.md
│   ├── architecture.md
│   ├── architecture/              # 분할된 아키텍처 (always_load)
│   │   ├── coding-standards.md
│   │   ├── tech-stack.md
│   │   └── source-tree.md
│   ├── epics/
│   ├── stories/                   # 개발 스토리
│   └── qa/
│       └── gates/                 # QA 게이트 결정
├── src/
│   └── my_auto_stock/             # 메인 패키지
│       ├── __init__.py
│       ├── cli.py                 # CLI 진입점
│       ├── config.py              # 설정
│       ├── engine.py              # TradingEngine
│       ├── domain/                # 도메인 모델
│       │   ├── signal.py
│       │   ├── order.py
│       │   ├── position.py
│       │   └── portfolio.py
│       ├── data/                  # 데이터 수집/저장
│       │   ├── collector.py
│       │   └── repository.py
│       ├── strategy/              # 매매 전략
│       │   ├── base.py
│       │   ├── sma_cross.py
│       │   └── rsi.py
│       ├── risk/                  # 리스크 매니저
│       │   └── manager.py
│       ├── execution/             # 주문 실행
│       │   ├── broker.py
│       │   └── paper_broker.py
│       ├── backtest/              # 백테스트
│       │   ├── engine.py
│       │   └── metrics.py
│       └── notify/
│           └── notifier.py
├── tests/
│   ├── test_strategy.py
│   ├── test_risk.py
│   ├── test_paper_broker.py
│   └── test_backtest.py
├── requirements.txt
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```
