from __future__ import annotations

import pandas as pd

from app.models.schemas import RiskScores, ScoreDetail


def _detail(score: float, reasons: list[str]) -> ScoreDetail:
    score = round(max(0.0, min(score, 100.0)), 2)
    return ScoreDetail(score=score, probability=round(score / 100, 4), reasons=reasons)


def score_trend_reversal(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 2:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    previous = df.iloc[-2]
    score = 0.0
    reasons: list[str] = []

    if latest["close"] < latest["ma20"]:
        score += 20
        reasons.append("종가가 20일 평균 아래입니다")
    if latest["ma5"] < latest["ma20"]:
        score += 20
        reasons.append("5일 평균이 20일 평균 아래입니다")
    if latest["close"] < previous["low"]:
        score += 20
        reasons.append("전일 저가를 밑도는 종가입니다")
    if latest["macd_histogram"] < previous["macd_histogram"]:
        score += 20
        reasons.append("MACD histogram이 둔화되었습니다")
    if latest["is_bearish"] and latest["volume"] > latest["volume_ma20"]:
        score += 20
        reasons.append("거래량 증가 음봉입니다")
    return _detail(score, reasons)


def score_overheated(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 2:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    score = 0.0
    reasons: list[str] = []

    if latest["rsi14"] > 70:
        score += 20
        reasons.append("RSI가 70을 넘었습니다")
    if latest["rsi14"] > 80:
        score += 20
        reasons.append("RSI가 80을 넘었습니다")
    if latest["ma20"] and latest["close"] / latest["ma20"] - 1 >= 0.15:
        score += 20
        reasons.append("20일 평균 대비 이격이 큽니다")
    if latest["volume_ratio"] >= 3:
        score += 20
        reasons.append("거래량이 20일 평균의 3배 이상입니다")
    if latest["is_bullish"] and latest["body_ratio"] > 0.55 and latest["upper_wick_ratio"] > 0.2:
        score += 20
        reasons.append("장대 양봉 이후 윗꼬리가 관찰됩니다")
    return _detail(score, reasons)


def score_breakdown(df: pd.DataFrame) -> ScoreDetail:
    if len(df) < 20:
        return _detail(0, ["데이터가 부족합니다"])
    latest = df.iloc[-1]
    previous = df.iloc[-2]
    recent = df.tail(20)
    score = 0.0
    reasons: list[str] = []

    if latest["close"] < latest["ma20"]:
        score += 20
        reasons.append("20일 평균 아래로 내려왔습니다")
    if latest["close"] < latest["ma60"]:
        score += 20
        reasons.append("60일 평균 아래로 내려왔습니다")
    if latest["close"] < previous["low"]:
        score += 20
        reasons.append("전저점 이탈이 관찰됩니다")
    box_low = recent["low"].min()
    if latest["close"] < box_low * 1.01:
        score += 20
        reasons.append("박스권 하단 근처 또는 아래입니다")
    failed_breakout = previous["high"] >= recent["high"].max() and latest["close"] < previous["close"]
    if failed_breakout:
        score += 20
        reasons.append("돌파 시도 이후 저항 아래로 복귀했습니다")
    return _detail(score, reasons)


def evaluate_risks(df: pd.DataFrame) -> RiskScores:
    return RiskScores(
        trend_reversal=score_trend_reversal(df),
        overheated=score_overheated(df),
        breakdown=score_breakdown(df),
    )
