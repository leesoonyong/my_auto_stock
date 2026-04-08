# Coding Standards

## Python

- **버전**: Python 3.11+
- **포맷터**: `ruff format` + `black` (line length 100)
- **린터**: `ruff check`
- **타입**: 모든 public 함수/메서드에 type hint 필수
- **Docstring**: Google 스타일

## 명명 규칙

- 모듈: `snake_case`
- 클래스: `PascalCase`
- 함수/변수: `snake_case`
- 상수: `UPPER_SNAKE_CASE`
- private: `_prefix`

## 함수 규칙

- 최대 30줄 (예외: 데이터 변환 함수)
- 인자 5개 이하
- 단일 책임

## 주식 자동매매 도메인 규칙

- **금액 계산**: `Decimal` 사용 금지 시 `float`이라도 반올림 명시
- **시간**: 항상 timezone-aware (`Asia/Seoul`)
- **종목 코드**: 6자리 문자열 (예: `"005930"`)
- **수량**: `int` (주식 단위)
- **주문 ID**: UUID4 + timestamp

## 금지 사항

- ❌ 하드코딩된 API Key
- ❌ `print()` (대신 `logger`)
- ❌ Bare `except:`
- ❌ 라이브 모드에서 디버그 코드
