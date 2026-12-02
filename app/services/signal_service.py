from __future__ import annotations

import pandas as pd

from app.models.schemas import EnsembleSignal, ForecastResult, PatternScores, RagAnalysis, RiskScores
from app.services.pattern_service import CONDITION_LABELS


def _clamp(value: float) -> float:
    return max(0.0, min(value, 1.0))


def _label(interest_probability: float, risk_probability: float) -> str:
    if risk_probability >= 0.7:
        return "위험"
    if risk_probability >= 0.45:
        return "주의"
    if interest_probability >= 0.62:
        return "관심"
    return "관망"


def compose_signal(
    frame: pd.DataFrame,
    pattern_scores: PatternScores,
    risk_scores: RiskScores,
    forecast: ForecastResult,
    rag: RagAnalysis,
    model_probabilities: dict[str, float] | None = None,
) -> EnsembleSignal:
    latest = frame.iloc[-1]
    opportunity_score = max(
        getattr(pattern_scores, name).probability for name in type(pattern_scores).model_fields
    )
    risk_probability = max(
        risk_scores.trend_reversal.probability,
        risk_scores.overheated.probability,
        risk_scores.breakdown.probability,
    )
    forecast_boost = (forecast.direction_probability - 0.5) * 0.35
    sentiment_boost = rag.sentiment_score * 0.08
    interest_probability = _clamp(opportunity_score * 0.7 + forecast_boost + sentiment_boost)

    if model_probabilities:
        interest_probability = _clamp(
            interest_probability * 0.6 + model_probabilities.get("interest_probability", 0.5) * 0.4
        )
        risk_probability = _clamp(risk_probability * 0.7 + model_probabilities.get("risk_probability", 0.3) * 0.3)

    watch_probability = _clamp(1 - max(interest_probability, risk_probability * 0.85))
    final_signal = _label(interest_probability, risk_probability)
    reasons = _collect_reasons(pattern_scores, risk_scores, forecast, rag)

    close = float(latest["close"])
    atr = float(latest.get("atr14", 0) or 0)
    low_20d = float(latest.get("low_20d", close) or close)
    high_20d = float(latest.get("high_20d", close) or close)
    invalidation_price = min(low_20d, close - atr) if atr else low_20d
    loss_limit_candidate = max(0.0, close - atr * 1.2) if atr else None
    target_candidate = max(high_20d, close + atr * 1.8) if atr else high_20d

    return EnsembleSignal(
        interest_probability=round(interest_probability, 4),
        watch_probability=round(watch_probability, 4),
        risk_probability=round(risk_probability, 4),
        final_signal=final_signal,  # type: ignore[arg-type]
        reasons=reasons,
        invalidation_price=round(invalidation_price, 2) if invalidation_price else None,
        loss_limit_candidate=round(loss_limit_candidate, 2) if loss_limit_candidate else None,
        target_candidate=round(target_candidate, 2) if target_candidate else None,
    )


def _collect_reasons(
    pattern_scores: PatternScores,
    risk_scores: RiskScores,
    forecast: ForecastResult,
    rag: RagAnalysis,
) -> list[str]:
    reasons: list[str] = []
    best_pattern = max(
        [(CONDITION_LABELS.get(name, name), getattr(pattern_scores, name)) for name in type(pattern_scores).model_fields],
        key=lambda item: item[1].score,
    )
    highest_risk = max(
        [
            ("추세 전환", risk_scores.trend_reversal),
            ("과열", risk_scores.overheated),
            ("이탈", risk_scores.breakdown),
        ],
        key=lambda item: item[1].score,
    )
    reasons.append(f"{best_pattern[0]} 참고 확률 {best_pattern[1].probability:.0%}")
    reasons.append(f"{highest_risk[0]} 위험 확률 {highest_risk[1].probability:.0%}")
    reasons.extend(best_pattern[1].reasons[:2])
    reasons.extend(highest_risk[1].reasons[:2])
    reasons.append(f"기본 시계열 방향 확률 {forecast.direction_probability:.0%}")
    if rag.source != "disabled":
        reasons.append(f"뉴스/공시 감성 점수 {rag.sentiment_score:.2f}")
    return reasons[:8]
