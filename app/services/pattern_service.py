from __future__ import annotations

import math

import pandas as pd

from app.models.schemas import PatternScores, ScoreDetail


CONDITION_LABELS = {
    "pullback": "눌림목",
    "rebound": "반등",
    "bottom": "바닥 확인",
    "ma5_breakout": "5일선 돌파",
    "ma5_prebreakout": "5일선 돌파 임박",
    "price_breakout": "가격 박스 돌파",
    "volatility_squeeze": "변동성 수축",
    "momentum_trend": "모멘텀 추세",
    "volume_accumulation": "거래량 축적",
    "ichimoku_bullish": "일목 추세",
    "mean_reversion": "평균회귀 후보",
}


def _probability(score: float) -> float:
    return round(max(0.0, min(score / 100, 1.0)), 4)


def _detail(score: float, reasons: list[str]) -> ScoreDetail:
    score = round(max(0.0, min(score, 100.0)), 2)
    return ScoreDetail(score=score, probability=_probability(score), reasons=reasons)


def _is_true(value: object) -> bool:
    return bool(value) if value == value else False


def _targets_from_flags(latest: pd.Series, prefix: str) -> list[str]:
    targets: list[str] = []
    for target in (20, 60, 120):
        if _is_true(latest.get(f"{prefix}_ma{target}")):
            targets.append(f"MA{target}")
    return targets


def score_pullback(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 2:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    recent = df.tail(20)
    score = 0.0
    reasons: list[str] = []

    if latest["close"] > latest["ma60"]:
        score += 15
        reasons.append("종가가 60일 평균 위에 있습니다")
    if latest["ma20"] > latest["ma60"]:
        score += 15
        reasons.append("20일 평균이 60일 평균 위에 있습니다")
    drawdown = latest["drawdown_from_20d_high"]
    if -15 <= drawdown <= -3:
        score += 20
        reasons.append("최근 고점 대비 조정 폭이 관찰 범위에 있습니다")
    near_ma20 = abs(latest["close"] / latest["ma20"] - 1) <= 0.03
    near_ma60 = abs(latest["close"] / latest["ma60"] - 1) <= 0.04
    if near_ma20 or near_ma60:
        score += 15
        reasons.append("주요 이동평균선 근처에서 가격이 형성되었습니다")
    if latest["volume_ma5"] < latest["volume_ma20"]:
        score += 10
        reasons.append("단기 거래량이 20일 평균보다 낮습니다")
    if 40 <= latest["rsi14"] <= 60:
        score += 10
        reasons.append("RSI가 중립 범위에 있습니다")
    previous_close = df.iloc[-2]["close"]
    recovered_ma = latest["close"] > latest["ma5"] or latest["close"] > latest["ma20"]
    if recovered_ma and latest["close"] >= previous_close:
        score += 15
        reasons.append("종가가 단기 평균선을 회복하는 흐름입니다")

    if recent["close"].iloc[-1] < recent["close"].iloc[0]:
        score -= 5
    return _detail(score, reasons)


def score_rebound(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 3:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    previous = df.iloc[-2]
    recent = df.tail(10)
    score = 0.0
    reasons: list[str] = []

    if recent["close"].iloc[-2] < recent["close"].iloc[0] and latest["is_bullish"]:
        score += 20
        reasons.append("최근 하락 뒤 양봉이 확인되었습니다")
    if latest["lower_wick_ratio"] > previous["lower_wick_ratio"]:
        score += 15
        reasons.append("밑꼬리 비율이 전일보다 커졌습니다")
    if latest["close"] > previous["high"]:
        score += 20
        reasons.append("전일 고가를 넘는 종가가 나왔습니다")
    if latest["volume"] >= latest["volume_ma20"]:
        score += 15
        reasons.append("거래량이 20일 평균 이상입니다")
    if latest["rsi14"] > previous["rsi14"]:
        score += 15
        reasons.append("RSI가 전일보다 상승했습니다")
    support = latest["low_20d"]
    if latest["close"] > support and abs(latest["close"] / support - 1) <= 0.08:
        score += 15
        reasons.append("단기 지지권 근처에서 종가가 회복되었습니다")

    return _detail(score, reasons)


def score_bottom(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 25:
        return _detail(0, ["쌍바닥 후보 판단에는 최소 25개 캔들이 필요합니다"])
    latest = df.iloc[-1]
    recent = df.tail(25).reset_index(drop=True)
    lows = recent.nsmallest(2, "low").sort_index()
    score = 0.0
    reasons: list[str] = []

    if len(lows) == 2:
        first_low, second_low = lows.iloc[0], lows.iloc[1]
        if first_low["low"] > 0 and abs(second_low["low"] / first_low["low"] - 1) <= 0.03:
            score += 25
            reasons.append("두 저점의 가격 차이가 3% 이내입니다")
        neckline = recent.loc[lows.index[0] : lows.index[1], "high"].max()
        if math.isfinite(neckline) and latest["close"] > neckline:
            score += 20
            reasons.append("중간 고점 돌파가 관찰되었습니다")
    if latest["volume"] > latest["volume_ma20"]:
        score += 15
        reasons.append("거래량이 20일 평균보다 증가했습니다")
    if latest["close"] > latest["ma20"]:
        score += 15
        reasons.append("종가가 20일 평균 위로 올라왔습니다")
    if latest["macd_histogram"] > df.iloc[-2]["macd_histogram"]:
        score += 15
        reasons.append("MACD histogram이 개선되었습니다")
    if latest["close"] > recent["close"].median():
        score += 10
        reasons.append("최근 가격 분포의 중간값 위에 있습니다")

    return _detail(score, reasons)


def score_ma5_breakout(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 5:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    crossed_targets = _targets_from_flags(latest, "ma5_cross_above")
    if crossed_targets:
        score += min(60, 24 * len(crossed_targets))
        reasons.append(f"5일선이 {', '.join(crossed_targets)} 위로 돌파했습니다")
    else:
        reasons.append("5일선 돌파 기본 조건은 아직 충족되지 않았습니다")
    if latest["volume"] > latest["volume_ma5"]:
        score += 15
        reasons.append("거래량이 5일 평균보다 큽니다")
    if latest["ma5"] > df.iloc[-2]["ma5"]:
        score += 15
        reasons.append("5일선 기울기가 상승 중입니다")
    if latest["macd_histogram"] > 0:
        score += 5
        reasons.append("MACD histogram이 양수입니다")
    if latest["rsi14"] < 70:
        score += 10
        reasons.append("RSI가 과열 기준 아래입니다")
    else:
        reasons.append("RSI가 70 이상으로 과열 구간에 있습니다")
    return _detail(score, reasons)


def score_ma5_prebreakout(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 8:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    near_targets = _targets_from_flags(latest, "ma5_near_cross")
    if near_targets:
        score += min(60, 24 * len(near_targets))
        reasons.append(f"5일선이 {', '.join(near_targets)}에 가까워지고 있습니다")
    if latest["ma5"] > df.iloc[-4]["ma5"]:
        score += 10
        reasons.append("5일 평균 기울기가 상승 중입니다")
    if latest["close"] > latest["ma5"]:
        score += 10
        reasons.append("종가가 5일선 위에서 유지됩니다")
    if latest["volume"] >= latest["volume_ma5"] * 0.8:
        score += 10
        reasons.append("거래량이 급감하지 않았습니다")
    if latest["macd_histogram"] > df.iloc[-2]["macd_histogram"]:
        score += 10
        reasons.append("MACD histogram이 개선되었습니다")
    if 40 <= latest["rsi14"] <= 68:
        score += 10
        reasons.append("RSI가 관찰 가능한 중립 상승 범위입니다")
    if latest["close"] > latest["ma20"]:
        score += 5
        reasons.append("종가가 20일 이동평균선 위에 있습니다")
    return _detail(score, reasons)


def score_price_breakout(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 25:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    previous = df.iloc[-2]
    score = 0.0
    reasons: list[str] = []
    if previous["close"] <= previous["donchian_upper_20"] and latest["close"] > previous["donchian_upper_20"]:
        score += 30
        reasons.append("20일 가격 상단을 넘어서는 흐름입니다")
    if latest["close"] >= latest["high_60d"] * 0.99:
        score += 15
        reasons.append("60일 고점권에 접근했습니다")
    if latest["volume_ratio"] >= 1.4:
        score += 15
        reasons.append("거래량이 20일 평균보다 뚜렷하게 큽니다")
    if latest["adx14"] >= 20 and latest["plus_di14"] > latest["minus_di14"]:
        score += 15
        reasons.append("ADX/DMI가 추세 강화를 가리킵니다")
    if latest["close"] > latest["bollinger_upper"]:
        score += 10
        reasons.append("종가가 Bollinger 상단 위에 있습니다")
    if latest["cmf20"] > 0:
        score += 10
        reasons.append("CMF가 양수입니다")
    if latest["close"] > latest["vwap20"]:
        score += 5
        reasons.append("종가가 20일 VWAP 위에 있습니다")
    return _detail(score, reasons)


def score_volatility_squeeze(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 60:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    inside_keltner = latest["bollinger_upper"] < latest["keltner_upper"] and latest["bollinger_lower"] > latest["keltner_lower"]
    if inside_keltner:
        score += 30
        reasons.append("Bollinger Band가 Keltner Channel 안으로 수축했습니다")
    if latest["bollinger_width_percentile120"] <= 0.25:
        score += 25
        reasons.append("Bollinger Band 폭이 낮은 백분위권입니다")
    if latest["volume_ma5"] < latest["volume_ma20"]:
        score += 15
        reasons.append("단기 거래량이 20일 평균보다 낮습니다")
    if abs(latest["close_zscore20"]) <= 1:
        score += 10
        reasons.append("종가가 20일 평균 주변에 머물러 있습니다")
    if latest["atr_percent"] < df["atr_percent"].tail(60).median():
        score += 10
        reasons.append("ATR 비율이 최근 중앙값보다 낮습니다")
    if latest["inside_bar"]:
        score += 10
        reasons.append("Inside bar가 관찰됩니다")
    return _detail(score, reasons)


def score_momentum_trend(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 60:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    if latest["close"] > latest["ma20"] > latest["ma60"]:
        score += 20
        reasons.append("종가와 이동평균 배열이 상승 방향입니다")
    if latest["roc20"] > 0 and latest["roc60"] > 0:
        score += 20
        reasons.append("20일/60일 수익률 모멘텀이 양수입니다")
    if latest["macd"] > latest["macd_signal"]:
        score += 15
        reasons.append("MACD가 signal 위에 있습니다")
    if latest["adx14"] >= 20:
        score += 15
        reasons.append("ADX가 추세 구간을 가리킵니다")
    if latest["aroon_oscillator25"] > 30:
        score += 10
        reasons.append("Aroon oscillator가 상승 방향입니다")
    if 50 <= latest["rsi14"] <= 75:
        score += 10
        reasons.append("RSI가 상승 우위 범위입니다")
    if latest["supertrend_10_3_direction"] > 0:
        score += 10
        reasons.append("Supertrend가 상승 방향입니다")
    return _detail(score, reasons)


def score_volume_accumulation(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 25:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    if latest["obv"] > latest["obv_ema20"]:
        score += 20
        reasons.append("OBV가 20일 EMA 위에 있습니다")
    if latest["cmf20"] > 0.05:
        score += 20
        reasons.append("CMF가 양수권에서 유지됩니다")
    if latest["pvt"] > df["pvt"].tail(20).median():
        score += 15
        reasons.append("PVT가 최근 중앙값 위에 있습니다")
    if latest["close"] > latest["vwap20"]:
        score += 15
        reasons.append("종가가 20일 VWAP 위에 있습니다")
    if latest["volume_ratio"] >= 1 and latest["close"] >= df.iloc[-2]["close"]:
        score += 15
        reasons.append("가격 유지와 함께 거래량이 증가했습니다")
    if latest["force_index13"] > 0:
        score += 15
        reasons.append("Force Index가 양수입니다")
    return _detail(score, reasons)


def score_ichimoku_bullish(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 60:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    if latest["close"] > latest["ichimoku_cloud_top"]:
        score += 25
        reasons.append("종가가 일목 구름 상단 위에 있습니다")
    if latest["ichimoku_tenkan"] > latest["ichimoku_kijun"]:
        score += 20
        reasons.append("전환선이 기준선 위에 있습니다")
    if latest["ichimoku_span_a"] > latest["ichimoku_span_b"]:
        score += 15
        reasons.append("선행 Span A가 Span B 위에 있습니다")
    if latest["close"] > df.iloc[-26]["close"]:
        score += 15
        reasons.append("현재 종가가 26일 전 종가 위에 있습니다")
    if latest["ma20"] > latest["ma60"]:
        score += 15
        reasons.append("20일 평균이 60일 평균 위에 있습니다")
    if latest["plus_di14"] > latest["minus_di14"]:
        score += 10
        reasons.append("DMI가 상승 방향입니다")
    return _detail(score, reasons)


def score_mean_reversion(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 25:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []
    if latest["bollinger_percent_b"] <= 0.15:
        score += 25
        reasons.append("가격이 Bollinger 하단권에 있습니다")
    if latest["rsi14"] <= 35:
        score += 20
        reasons.append("RSI가 낮은 구간입니다")
    if latest["williams_r14"] <= -80:
        score += 15
        reasons.append("Williams %R이 낮은 구간입니다")
    if latest["close_zscore20"] <= -1:
        score += 15
        reasons.append("종가가 20일 평균 대비 낮은 z-score입니다")
    if latest["hammer"] or latest["bullish_engulfing"]:
        score += 15
        reasons.append("하단 반응형 캔들 패턴이 관찰됩니다")
    if latest["volume_ratio"] >= 1:
        score += 10
        reasons.append("거래량 확인이 동반됩니다")
    return _detail(score, reasons)


def evaluate_patterns(df: pd.DataFrame) -> PatternScores:
    return PatternScores(
        pullback=score_pullback(df),
        rebound=score_rebound(df),
        bottom=score_bottom(df),
        ma5_breakout=score_ma5_breakout(df),
        ma5_prebreakout=score_ma5_prebreakout(df),
        price_breakout=score_price_breakout(df),
        volatility_squeeze=score_volatility_squeeze(df),
        momentum_trend=score_momentum_trend(df),
        volume_accumulation=score_volume_accumulation(df),
        ichimoku_bullish=score_ichimoku_bullish(df),
        mean_reversion=score_mean_reversion(df),
    )
