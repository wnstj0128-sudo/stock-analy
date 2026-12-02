# Stock AI Analyzer

토스증권 Open API adapter 구조를 가진 FastAPI 기반 주식 분석 웹앱입니다. 실제 API 키가 없어도 mock 데이터로 대시보드, 모니터링, 조건검색, 백테스트를 실행할 수 있습니다.

모든 화면의 신호는 확률 기반 참고 정보입니다. 투자 추천이 아닌 분석 참고용이며 최종 판단과 책임은 사용자에게 있습니다.

## 기능

- 토스증권 Open API 연동 경계: `TossInvestClient`
- mock market data fallback
- MA, EMA, MACD, RSI, Bollinger Band, ATR, 거래량, 고점/저점, 캔들 비율, 갭 지표
- 눌림목, 반등, 바닥 확인 조건 점수
- MA5 돌파, MA5 돌파 임박, 가격 박스 돌파, 변동성 수축, 모멘텀 추세, 거래량 축적, 일목 추세, 평균회귀 후보 조건 점수
- 추세 전환, 과열, 이탈 위험 점수
- ADX/DMI, Stochastic, Williams %R, CCI, MFI, ROC, Aroon, TSI, Ultimate Oscillator, Donchian, Keltner, VWAP, OBV, CMF, PVT, Force Index, Ichimoku, Supertrend, 주요 캔들 패턴
- baseline 시계열 예측 adapter
- LightGBM, XGBoost, CatBoost ensemble loader 구조
- rule-based 뉴스/공시 감성 fallback
- 백테스트 JSON/CSV 저장
- 실제 주문 함수는 구현하지 않고 stub만 제공

## 설치

```bash
python -m venv .venv
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

Windows PowerShell에서 가상환경 활성화가 막히면 아래처럼 실행할 수 있습니다.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

실행 후 브라우저에서 `http://localhost:8000`으로 접속합니다.

## .env 작성

`.env.example`을 `.env`로 복사한 뒤 로컬에서만 값을 넣습니다. `.env`는 `.gitignore`에 포함되어 있습니다.

```env
TOSSINVEST_CLIENT_ID=
TOSSINVEST_CLIENT_SECRET=
TOSSINVEST_ACCOUNT=
TOSS_ENABLE_TRADING=false
```

키가 없으면 앱은 mock 데이터를 사용합니다. 실제 API 요청 구현부에서 키가 없을 때는 `환경변수가 설정되지 않았습니다`라는 메시지만 사용하도록 했습니다.

## 보안 원칙

- API 키와 토큰은 코드, README, 테스트, 로그 예시에 넣지 않습니다.
- `Authorization`, 토큰, client secret, 계좌 값은 redaction 대상입니다.
- access token은 메모리에만 저장하도록 adapter 경계를 구성했습니다.
- 실제 주문은 기본 비활성화입니다.
- 주문 관련 서버 엔드포인트도 기본 설정에서는 차단됩니다.
- 토스 공식 엔드포인트가 확인되기 전까지 실제 API 메서드는 TODO 상태입니다.

## 화면

- `/`: 분석 대시보드
- `/realtime`: 관심 종목 모니터링
- `/screener`: 조건검색 및 CSV 다운로드
- `/api/ma5-crossovers`: MA5 돌파/돌파 임박 후보 JSON
- `/backtest`: 백테스트 실행과 결과 확인

## 테스트

```bash
pytest
```

포함된 테스트:

- 환경변수 누락 시 안전 메시지 사용
- 민감정보 redaction
- mock 현재가/캔들 조회
- 기술지표 계산
- 조건/위험 점수 확률 범위 검증
- 모델 파일 없이 rule-based fallback 작동
- 백테스트 결과 저장
- 사용자-facing 금지 문구 가드

## 프로젝트 구조

```text
app/
  main.py
  config.py
  security.py
  clients/
  services/
  models/
  ml/
  templates/
  static/
data/
  raw/
  processed/
  models/
tests/
```

## 향후 확장

- 토스증권 공식 OpenAPI 스펙 확인 후 endpoint/path/parameter 구현
- 학습 데이터셋 구성 후 LightGBM, XGBoost, CatBoost training entrypoint 완성
- ChromaDB 또는 FAISS 기반 RAG 저장소 연결
- Chronos, TimesFM, TimeGPT adapter에 실제 provider 연동
- 시간 순서 train/test split 기반 성능 리포트 강화
