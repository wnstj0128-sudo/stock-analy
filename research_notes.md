# Research Notes

## 현재 상태

- 인터넷 검색으로 토스증권 Open API의 공식 endpoint와 parameter를 확인하지 못했습니다.
- 따라서 실제 호출부는 `app/clients/toss_client.py`에 adapter와 TODO를 남기고 mock client로 실행 가능하게 구성했습니다.
- 사용자가 공식 문서, OpenAPI spec, PDF, URL, 뉴스/공시 텍스트 자료를 제공하면 RAG/전략 라이브러리에 반영합니다.
- 2026-07-06에 공개 웹 자료와 논문 정보를 추가 조사했습니다. 유튜브는 제목/설명/검색 결과 수준의 공개 정보만 참고했고 영상 다운로드나 자막 수집은 하지 않았습니다.

## 참고 출처

| 출처 | 확인한 아이디어 | 구현 반영 |
| --- | --- | --- |
| TA-Lib Functions, https://ta-lib.org/functions/ | overlap, momentum, volatility, volume, pattern 범주 | 지표 범주 확장 |
| TA-Lib homepage, https://ta-lib.org/ | ADX, MACD, RSI, Stochastic, Bollinger, candlestick pattern 범주 | 모멘텀/변동성/캔들 패턴 확장 |
| Brock, Lakonishok, LeBaron, Simple Technical Trading Rules, https://www.santafe.edu/research/results/working-papers/simple-technical-trading-rules-and-the-stochastic- | moving average와 trading range break 규칙 | MA5 돌파, Donchian/박스 돌파 |
| Lo, Mamaysky, Wang, Foundations of Technical Analysis, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=228099 | 자동화된 차트 패턴 인식의 필요성 | 캔들/박스/바닥 조건 점수화 |
| Jegadeesh, Titman, Returns to Buying Winners and Selling Losers, https://ideas.repec.org/a/bla/jfinan/v48y1993i1p65-91.html | 과거 수익률 기반 모멘텀 | ROC/모멘텀 추세 조건 |
| StockCharts Ichimoku Cloud, https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/ichimoku-cloud | 일목 구름의 추세/지지/저항 해석 | 일목 추세 조건 |
| Fidelity ATR guide, https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/atr | ATR 기반 변동성 측정 | Keltner/Supertrend/ATR 비율 |
| 공개 YouTube 검색 결과: moving average crossover, 5일선/20일선 돌파, 이동평균선 조건검색 | 이동평균 돌파/수렴 후보 탐색 아이디어 | MA5 돌파/돌파 임박 스크리너 |

## 전략 아이디어 정리

| 주제 | 구현 상태 | 백테스트 필요 여부 |
| --- | --- | --- |
| 눌림목 | 이동평균, 고점 대비 조정, 거래량 감소, RSI, 평균선 회복 조건으로 구현 | 필요 |
| 반등 | 양봉, 밑꼬리, 전일 고가 돌파, 거래량, RSI 개선 조건으로 구현 | 필요 |
| 바닥 확인 | 쌍바닥 후보, 중간 고점 돌파, 거래량, 20일 평균 회복, MACD 개선 조건으로 구현 | 필요 |
| 위험 감지 | 추세 전환, 과열, 이탈 조건으로 구현 | 필요 |
| 뉴스/공시 해석 | rule-based sentiment fallback 구현 | 자료 추가 후 필요 |
| MA5 돌파 | 5일 평균이 20/60/120일 평균 위로 전환되는 조건으로 구현 | 필요 |
| MA5 돌파 임박 | 5일 평균과 20/60/120일 평균 간격 축소, 5일 평균 상승 기울기, 종가/거래량 확인 조건으로 구현 | 필요 |
| 가격 박스 돌파 | Donchian 20일 상단, 60일 고점권, 거래량, ADX/DMI, Bollinger 상단 조건으로 구현 | 필요 |
| 변동성 수축 | Bollinger 폭 백분위, Keltner 내부 수축, ATR 비율, inside bar 조건으로 구현 | 필요 |
| 모멘텀 추세 | ROC, MACD, ADX, Aroon, RSI, Supertrend 조건으로 구현 | 필요 |
| 거래량 축적 | OBV, CMF, PVT, VWAP, Force Index 조건으로 구현 | 필요 |
| 일목 추세 | 구름 상단, 전환선/기준선, Span A/B, 26일 전 종가 비교로 구현 | 필요 |
| 평균회귀 후보 | Bollinger %B, RSI, Williams %R, z-score, 하단 반응형 캔들 조건으로 구현 | 필요 |

## 구현 조건

- 모든 화면의 신호는 확률 기반 참고 정보로 표시합니다.
- look-ahead bias 방지를 위해 백테스트 조건 계산에는 진입 시점 이전 데이터만 사용합니다.
- 모델 파일이 없어도 baseline과 rule-based fallback으로 앱이 실행됩니다.
- 새 지표와 조건도 동일하게 참고 확률로만 표시하며, 단일 조건만으로 결론을 내리지 않도록 점수와 근거를 함께 보여줍니다.
