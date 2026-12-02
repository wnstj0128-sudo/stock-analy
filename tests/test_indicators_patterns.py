from __future__ import annotations

from app.clients.toss_client import generate_mock_candles
from app.services.indicator_service import calculate_indicators, candles_to_frame
from app.services.pattern_service import evaluate_patterns
from app.services.risk_service import evaluate_risks


def test_indicator_columns_are_calculated() -> None:
    frame = calculate_indicators(candles_to_frame(generate_mock_candles("005930", days=160)))
    latest = frame.iloc[-1]
    for column in [
        "ma5",
        "ma20",
        "ma60",
        "ma120",
        "macd",
        "rsi14",
        "atr14",
        "volume_ratio",
        "adx14",
        "cmf20",
        "obv",
        "donchian_upper_20",
        "keltner_upper",
        "ichimoku_cloud_top",
        "supertrend_10_3_direction",
        "ma5_gap_to_ma20",
        "ma5_cross_count",
        "ma5_near_cross_count",
    ]:
        assert column in frame.columns
        assert latest[column] == latest[column]


def test_pattern_and_risk_scores_are_probabilities() -> None:
    frame = calculate_indicators(candles_to_frame(generate_mock_candles("000660", days=180)))
    patterns = evaluate_patterns(frame)
    risks = evaluate_risks(frame)
    assert 0 <= patterns.pullback.probability <= 1
    assert 0 <= patterns.rebound.probability <= 1
    assert 0 <= patterns.bottom.probability <= 1
    assert 0 <= patterns.ma5_breakout.probability <= 1
    assert 0 <= patterns.ma5_prebreakout.probability <= 1
    assert 0 <= patterns.price_breakout.probability <= 1
    assert 0 <= patterns.volatility_squeeze.probability <= 1
    assert 0 <= patterns.momentum_trend.probability <= 1
    assert 0 <= patterns.volume_accumulation.probability <= 1
    assert 0 <= risks.trend_reversal.probability <= 1
    assert 0 <= risks.overheated.probability <= 1
    assert 0 <= risks.breakdown.probability <= 1
