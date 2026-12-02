from __future__ import annotations

from typing import Any

import pandas as pd

from app.models.schemas import ConditionCheck, PriceQuote, ScreenerRequest, ScreenerRow, StockProfile
from app.services.pattern_service import CONDITION_LABELS
from app.services.strategy_preset_service import score_label


def money(value: float | int | None) -> str:
    if value is None or value != value:
        return "-"
    return f"{float(value):,.0f}원"


def shares(value: float | int | None) -> str:
    if value is None or value != value:
        return "-"
    return f"{float(value):,.0f}주"


def number(value: float | int | None, digits: int = 2) -> str:
    if value is None or value != value:
        return "-"
    return f"{float(value):,.{digits}f}"


def date_text(value: Any) -> str:
    return str(value.date()) if hasattr(value, "date") else str(value)


def build_ma_breakout_checks(frame: pd.DataFrame, request: ScreenerRequest) -> list[ConditionCheck]:
    volume_column = f"volume_ma{request.volume_ma_period}"
    working = frame.copy()
    if volume_column not in working.columns:
        working[volume_column] = working["volume"].rolling(request.volume_ma_period, min_periods=1).mean()
    latest = working.iloc[-1]
    previous = working.iloc[-2]
    checks: list[ConditionCheck] = []
    for target in (20, 60, 120):
        target_column = f"ma{target}"
        crossed_today = bool(previous["ma5"] <= previous[target_column] and latest["ma5"] > latest[target_column])
        checks.append(
            ConditionCheck(
                title=f"5일선이 {target}일선 돌파",
                summary=f"5일 이동평균선이 {target}일 이동평균선 위로 올라왔습니다.",
                passed=crossed_today,
                status="pass" if crossed_today else "fail",
                actual=f"오늘 5일선 {money(latest['ma5'])} > 오늘 {target}일선 {money(latest[target_column])}",
                benchmark=f"전일 5일선 {money(previous['ma5'])} <= 전일 {target}일선 {money(previous[target_column])}",
                detail="단기 평균선이 더 긴 평균선을 위로 넘는지 확인합니다.",
            )
        )
    if request.require_volume_increase:
        volume_passed = bool(latest["volume"] > latest[volume_column])
        checks.append(
            ConditionCheck(
                title="거래량 증가",
                summary=f"오늘 거래량이 {request.volume_ma_period}일 평균 거래량보다 큽니다.",
                passed=volume_passed,
                status="pass" if volume_passed else "fail",
                actual=f"오늘 거래량 {shares(latest['volume'])}",
                benchmark=f"{request.volume_ma_period}일 평균 {shares(latest[volume_column])}",
                detail="돌파 시도에 거래 참여가 동반되는지 확인합니다.",
            )
        )
    if request.prefer_above_ma20:
        trend_passed = bool(latest["ma5"] > previous["ma5"])
        checks.append(
            ConditionCheck(
                title="5일선 상승 기울기",
                summary="5일선이 전일보다 높아지면 추세 점수를 더합니다.",
                passed=trend_passed,
                status="pass" if trend_passed else "info",
                actual=f"오늘 5일선 {money(latest['ma5'])}",
                benchmark=f"전일 5일선 {money(previous['ma5'])}",
                detail="5일선 기울기는 단기 흐름의 방향을 보여줍니다.",
            )
        )
    overheated = bool(latest["rsi14"] >= request.rsi_warning_level)
    checks.append(
        ConditionCheck(
            title="RSI 과열 경고",
            summary=f"RSI가 {request.rsi_warning_level:g} 이상이면 과열 가능성을 표시합니다.",
            passed=not overheated,
            status="warn" if overheated else "pass",
            actual=f"RSI {number(latest['rsi14'], 1)}",
            benchmark=f"경고 기준 {request.rsi_warning_level:g}",
            detail="과열 경고는 조건 제외가 아니라 주의 정보입니다.",
        )
    )
    return checks


def build_generic_checks(score_reasons: list[str]) -> list[ConditionCheck]:
    return [
        ConditionCheck(title=reason, summary=reason, passed=True, status="pass")
        for reason in score_reasons[:5]
    ]


def adjusted_ma5_score(base_score: float, checks: list[ConditionCheck], request: ScreenerRequest) -> float:
    if request.condition != "ma5_breakout":
        return base_score
    crossed_count = sum(1 for check in checks if check.title.startswith("5일선이") and check.passed)
    if crossed_count == 0:
        return min(base_score, 45)
    score = min(60, crossed_count * 24)
    for check in checks:
        if check.title == "거래량 증가" and check.passed:
            score += 15
        elif check.title == "5일선 상승 기울기" and check.passed:
            score += 15
        elif check.title == "RSI 과열 경고" and check.passed:
            score += 10
    return min(score, 100)


def chart_points_from_frame(frame: pd.DataFrame) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for _, row in frame.tail(40).iterrows():
        points.append(
            {
                "date": date_text(row["date"]),
                "open": round(float(row["open"]), 2),
                "high": round(float(row["high"]), 2),
                "low": round(float(row["low"]), 2),
                "close": round(float(row["close"]), 2),
                "ma5": round(float(row["ma5"]), 2),
                "ma20": round(float(row["ma20"]), 2),
                "ma60": round(float(row["ma60"]), 2),
                "ma120": round(float(row["ma120"]), 2),
                "breakout": bool(row.get("ma5_cross_any", False)),
            }
        )
    return points


def build_screener_row(
    *,
    symbol: str,
    profile: StockProfile,
    quote: PriceQuote,
    frame: pd.DataFrame,
    condition: str,
    score: float,
    probability: float,
    reasons: list[str],
    request: ScreenerRequest,
) -> ScreenerRow:
    latest = frame.iloc[-1]
    checks = build_ma_breakout_checks(frame, request) if condition == "ma5_breakout" else build_generic_checks(reasons)
    score = adjusted_ma5_score(score, checks, request)
    verdict, tone = score_label(score)
    passed = [check.title for check in checks if check.status == "pass"]
    warnings = [check.title for check in checks if check.status == "warn" or (check.status == "fail" and condition == "ma5_breakout")]
    marker = None
    if condition == "ma5_breakout" and any(check.title.startswith("5일선이") and check.passed for check in checks):
        marker = {
            "label": "5일선 돌파",
            "date": date_text(latest["date"]),
            "price": round(float(latest["ma5"]), 2),
        }
    return ScreenerRow(
        symbol=symbol,
        name=profile.name,
        market=profile.market,
        sector=profile.sector,
        theme=profile.theme,
        condition=condition,
        score=round(score, 2),
        probability=round(max(0, min(score / 100, 1)), 4),
        close=float(latest["close"]),
        change_rate=quote.change_rate,
        volume=quote.volume,
        rsi14=float(latest["rsi14"]),
        trading_value=float(latest["trading_value"]),
        verdict=verdict,
        score_tone=tone,  # type: ignore[arg-type]
        passed_conditions=passed,
        warning_conditions=warnings,
        condition_checks=checks,
        data_date=date_text(latest["date"]),
        data_source="실제 Toss API",
        chart_points=chart_points_from_frame(frame),
        breakout_marker=marker,
        reasons=reasons or [CONDITION_LABELS.get(condition, condition)],
    )
