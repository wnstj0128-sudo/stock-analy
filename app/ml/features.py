from __future__ import annotations

import pandas as pd


FEATURE_COLUMNS = [
    "close",
    "ma5",
    "ma20",
    "ma60",
    "ma120",
    "macd",
    "macd_signal",
    "macd_histogram",
    "rsi14",
    "atr14",
    "volume_ratio",
    "drawdown_from_20d_high",
    "bounce_from_20d_low",
    "body_ratio",
    "upper_wick_ratio",
    "lower_wick_ratio",
]


def build_latest_features(frame: pd.DataFrame) -> dict[str, float]:
    if frame.empty:
        return {}
    latest = frame.iloc[-1]
    features: dict[str, float] = {}
    for column in FEATURE_COLUMNS:
        value = latest.get(column)
        if value == value:
            features[column] = float(value)
    return features
