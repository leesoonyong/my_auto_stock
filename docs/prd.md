# Product Requirements Document (PRD): my_auto_stock

> **Author**: John (PM)
> **Version**: 0.1.0
> **Status**: Draft

## 1. Goals and Background Context

### Goals
- 규칙 기반 한국 주식 자동매매 시스템의 MVP 출시
- 백테스트로 검증된 전략만 라이브 운영
- 리스크 한도를 코드 레벨에서 강제

### Background
개인 투자자의 비효율적 매매를 자동화로 해결. BMAD-METHOD 기반 설계로
유지보수성과 확장성을 확보.

## 2. Requirements

### Functional Requirements (FR)

- **FR1**: 시스템은 한국투자증권 OpenAPI를 통해 KOSPI/KOSDAQ 시세를 수집해야 한다.
- **FR2**: 시스템은 일봉/분봉 데이터를 로컬 DB에 저장해야 한다.
- **FR3**: 시스템은 최소 2개의 매매 전략(SMA Cross, RSI)을 제공해야 한다.
- **FR4**: 시스템은 매매 신호 발생 시 Risk Manager 검증을 거쳐야 한다.
- **FR5**: 시스템은 paper / live 모드를 분리해야 한다.
- **FR6**: 시스템은 백테스트 결과 리포트(수익률, MDD, Sharpe)를 생성해야 한다.
- **FR7**: 시스템은 주문 실행 결과를 알림 채널로 전송해야 한다.
- **FR8**: 시스템은 장 마감 후 일별 손익 리포트를 생성해야 한다.

### Non-Functional Requirements (NFR)

- **NFR1**: 시그널 발생 → 주문 전송 지연 ≤ 1초
- **NFR2**: 일 99.9% 가용성 (장 시간 09:00~15:30 KST)
- **NFR3**: API Key는 환경변수 또는 암호화 저장소에서만 로드
- **NFR4**: 모든 주문은 멱등키(idempotency key)로 중복 방지
- **NFR5**: 주요 이벤트는 구조화 로그로 기록 (JSON)
- **NFR6**: 단위 테스트 커버리지 ≥ 80%

## 3. User Interface Design Goals

- **CLI 우선**: `python -m my_auto_stock run --strategy sma_cross`
- 향후 Web Dashboard 확장 가능 구조

## 4. Technical Assumptions

- **언어**: Python 3.11+
- **Repo**: Monorepo
- **DB**: SQLite (MVP) → PostgreSQL (확장)
- **Broker**: 한국투자증권 OpenAPI (REST + WebSocket)
- **테스트**: pytest
- **배포**: Docker (단일 컨테이너)

## 5. Epic List

| Epic | 제목 | 목표 |
| --- | --- | --- |
| Epic 1 | Foundation & Market Data | 프로젝트 기반 + 시세 수집 |
| Epic 2 | Strategy & Backtest | 전략 엔진 + 백테스트 |
| Epic 3 | Risk & Order Execution | 리스크 매니저 + 주문 실행 |
| Epic 4 | Operations & Notification | 운영 자동화 + 알림 |

## 6. Epic Details

### Epic 1: Foundation & Market Data

**목표**: 프로젝트 부트스트랩 및 시세 수집 파이프라인 구축

- **Story 1.1**: 프로젝트 스캐폴딩 (디렉터리, 의존성, 설정)
- **Story 1.2**: KIS API 클라이언트 모듈
- **Story 1.3**: Market Data Collector (일봉)
- **Story 1.4**: SQLite 저장 계층

### Epic 2: Strategy & Backtest

- **Story 2.1**: Strategy 추상 클래스
- **Story 2.2**: SMA Cross 전략 구현
- **Story 2.3**: RSI 전략 구현
- **Story 2.4**: Backtest 엔진
- **Story 2.5**: 성과 리포트 (Sharpe, MDD)

### Epic 3: Risk & Order Execution

- **Story 3.1**: Risk Manager (포지션/일손실 한도)
- **Story 3.2**: Order Executor (paper)
- **Story 3.3**: Order Executor (live - KIS)
- **Story 3.4**: Portfolio Manager

### Epic 4: Operations & Notification

- **Story 4.1**: 스케줄러 (장 시간 운영)
- **Story 4.2**: Slack/Telegram Notifier
- **Story 4.3**: 일별 리포트 생성
- **Story 4.4**: Docker 배포
