from __future__ import annotations

import numpy as np
import pandas as pd

from app.models.schemas import Candle


REQUIRED_COLUMNS = {"open", "high", "low", "close", "volume"}


def candles_to_frame(candles: list[Candle]) -> pd.DataFrame:
    frame = pd.DataFrame([candle.model_dump() for candle in candles])
    if frame.empty:
        return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values("date").reset_index(drop=True)
    return frame


def _safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return numerator / denominator.replace(0, np.nan)


def _weighted_moving_average(series: pd.Series, window: int) -> pd.Series:
    weights = np.arange(1, window + 1)
    return series.rolling(window, min_periods=1).apply(
        lambda values: float(np.dot(values, weights[-len(values) :]) / weights[-len(values) :].sum()),
        raw=True,
    )


def _aroon_position(values: np.ndarray, find_high: bool) -> float:
    if len(values) == 0:
        return np.nan
    index = int(np.argmax(values) if find_high else np.argmin(values))
    periods_since = len(values) - 1 - index
    return ((len(values) - periods_since) / len(values)) * 100


def _rolling_percentile(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window, min_periods=1).apply(
        lambda values: float(pd.Series(values).rank(pct=True).iloc[-1]),
        raw=False,
    )


def _calculate_supertrend(df: pd.DataFrame, atr: pd.Series, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    close = df["close"].astype(float)
    hl2 = (high + low) / 2
    basic_upper = hl2 + multiplier * atr
    basic_lower = hl2 - multiplier * atr
    final_upper = basic_upper.copy()
    final_lower = basic_lower.copy()
    direction = pd.Series(index=df.index, dtype=float)
    line = pd.Series(index=df.index, dtype=float)

    for index in range(len(df)):
        if index == 0:
            direction.iloc[index] = 1
            line.iloc[index] = final_lower.iloc[index]
            continue
        if basic_upper.iloc[index] < final_upper.iloc[index - 1] or close.iloc[index - 1] > final_upper.iloc[index - 1]:
            final_upper.iloc[index] = basic_upper.iloc[index]
        else:
            final_upper.iloc[index] = final_upper.iloc[index - 1]
        if basic_lower.iloc[index] > final_lower.iloc[index - 1] or close.iloc[index - 1] < final_lower.iloc[index - 1]:
            final_lower.iloc[index] = basic_lower.iloc[index]
        else:
            final_lower.iloc[index] = final_lower.iloc[index - 1]
        if close.iloc[index] > final_upper.iloc[index - 1]:
            direction.iloc[index] = 1
        elif close.iloc[index] < final_lower.iloc[index - 1]:
            direction.iloc[index] = -1
        else:
            direction.iloc[index] = direction.iloc[index - 1]
        line.iloc[index] = final_lower.iloc[index] if direction.iloc[index] > 0 else final_upper.iloc[index]

    return pd.DataFrame(
        {
            f"supertrend_{period}_{int(multiplier)}": line,
            f"supertrend_{period}_{int(multiplier)}_direction": direction,
        }
    )


def calculate_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"필수 가격 컬럼이 없습니다: {sorted(missing)}")

    df = frame.copy().sort_values("date").reset_index(drop=True)
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    open_price = df["open"].astype(float)
    volume = df["volume"].astype(float)

    for window in (5, 10, 20, 50, 60, 120, 200):
        df[f"ma{window}"] = close.rolling(window, min_periods=1).mean()

    for span in (5, 10, 20, 60, 120):
        df[f"ema{span}"] = close.ewm(span=span, adjust=False).mean()
    df["wma20"] = _weighted_moving_average(close, 20)
    df["wma60"] = _weighted_moving_average(close, 60)
    df["hma20"] = _weighted_moving_average(2 * _weighted_moving_average(close, 10) - _weighted_moving_average(close, 20), 4)
    ema20 = df["ema20"]
    df["dema20"] = 2 * ema20 - ema20.ewm(span=20, adjust=False).mean()
    ema20_of_ema = ema20.ewm(span=20, adjust=False).mean()
    df["tema20"] = 3 * ema20 - 3 * ema20_of_ema + ema20_of_ema.ewm(span=20, adjust=False).mean()

    df["ema12"] = close.ewm(span=12, adjust=False).mean()
    df["ema26"] = close.ewm(span=26, adjust=False).mean()
    df["macd"] = df["ema12"] - df["ema26"]
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_histogram"] = df["macd"] - df["macd_signal"]

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14, min_periods=1).mean()
    loss = (-delta.clip(upper=0)).rolling(14, min_periods=1).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi14"] = (100 - (100 / (1 + rs))).fillna(50)

    ma20 = df["ma20"]
    std20 = close.rolling(20, min_periods=1).std(ddof=0).fillna(0)
    df["bollinger_mid"] = ma20
    df["bollinger_upper"] = ma20 + 2 * std20
    df["bollinger_lower"] = ma20 - 2 * std20
    df["bollinger_width"] = _safe_divide(df["bollinger_upper"] - df["bollinger_lower"], ma20).fillna(0)
    df["bollinger_percent_b"] = _safe_divide(close - df["bollinger_lower"], df["bollinger_upper"] - df["bollinger_lower"]).fillna(0.5)
    df["bollinger_width_percentile120"] = _rolling_percentile(df["bollinger_width"], 120)

    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    df["atr14"] = true_range.rolling(14, min_periods=1).mean()
    df["atr_percent"] = _safe_divide(df["atr14"], close).fillna(0)
    df["historical_volatility20"] = close.pct_change().rolling(20, min_periods=2).std(ddof=0).fillna(0) * np.sqrt(252)

    df["keltner_mid"] = df["ema20"]
    df["keltner_upper"] = df["keltner_mid"] + 2 * df["atr14"]
    df["keltner_lower"] = df["keltner_mid"] - 2 * df["atr14"]
    for window in (20, 55):
        df[f"donchian_upper_{window}"] = high.rolling(window, min_periods=1).max()
        df[f"donchian_lower_{window}"] = low.rolling(window, min_periods=1).min()
        df[f"donchian_mid_{window}"] = (df[f"donchian_upper_{window}"] + df[f"donchian_lower_{window}"]) / 2
    df["close_zscore20"] = _safe_divide(close - ma20, std20.replace(0, np.nan)).fillna(0)
    df["range_zscore20"] = _safe_divide(true_range - true_range.rolling(20, min_periods=1).mean(), true_range.rolling(20, min_periods=2).std(ddof=0)).fillna(0)

    df["volume_ma5"] = volume.rolling(5, min_periods=1).mean()
    df["volume_ma10"] = volume.rolling(10, min_periods=1).mean()
    df["volume_ma20"] = volume.rolling(20, min_periods=1).mean()
    df["volume_ma60"] = volume.rolling(60, min_periods=1).mean()
    df["volume_ratio"] = _safe_divide(volume, df["volume_ma20"]).fillna(1)
    df["volume_zscore20"] = _safe_divide(volume - df["volume_ma20"], volume.rolling(20, min_periods=2).std(ddof=0)).fillna(0)
    df["vwap20"] = _safe_divide((close * volume).rolling(20, min_periods=1).sum(), volume.rolling(20, min_periods=1).sum()).fillna(close)
    obv_delta = np.where(close > previous_close, volume, np.where(close < previous_close, -volume, 0))
    df["obv"] = pd.Series(obv_delta, index=df.index).cumsum()
    df["obv_ema20"] = df["obv"].ewm(span=20, adjust=False).mean()
    money_flow_multiplier = _safe_divide((close - low) - (high - close), high - low).fillna(0)
    money_flow_volume = money_flow_multiplier * volume
    df["ad_line"] = money_flow_volume.cumsum()
    df["cmf20"] = _safe_divide(money_flow_volume.rolling(20, min_periods=1).sum(), volume.rolling(20, min_periods=1).sum()).fillna(0)
    df["pvt"] = (close.pct_change().fillna(0) * volume).cumsum()
    df["force_index13"] = (close.diff().fillna(0) * volume).ewm(span=13, adjust=False).mean()

    low14 = low.rolling(14, min_periods=1).min()
    high14 = high.rolling(14, min_periods=1).max()
    df["stochastic_k14"] = (_safe_divide(close - low14, high14 - low14) * 100).fillna(50)
    df["stochastic_d3"] = df["stochastic_k14"].rolling(3, min_periods=1).mean()
    df["williams_r14"] = (_safe_divide(high14 - close, high14 - low14) * -100).fillna(-50)
    typical_price = (high + low + close) / 3
    mean_deviation = typical_price.rolling(20, min_periods=1).apply(
        lambda values: float(np.mean(np.abs(values - np.mean(values)))),
        raw=True,
    )
    df["cci20"] = _safe_divide(typical_price - typical_price.rolling(20, min_periods=1).mean(), 0.015 * mean_deviation).fillna(0)
    raw_money_flow = typical_price * volume
    positive_money_flow = raw_money_flow.where(typical_price > typical_price.shift(1), 0)
    negative_money_flow = raw_money_flow.where(typical_price < typical_price.shift(1), 0)
    money_ratio = _safe_divide(
        positive_money_flow.rolling(14, min_periods=1).sum(),
        negative_money_flow.rolling(14, min_periods=1).sum(),
    )
    df["mfi14"] = (100 - (100 / (1 + money_ratio))).fillna(50)
    for window in (5, 10, 20, 60, 120):
        df[f"roc{window}"] = close.pct_change(window).fillna(0) * 100
    df["momentum10"] = close.diff(10).fillna(0)

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0), index=df.index)
    tr14 = true_range.rolling(14, min_periods=1).sum()
    df["plus_di14"] = (_safe_divide(plus_dm.rolling(14, min_periods=1).sum(), tr14) * 100).fillna(0)
    df["minus_di14"] = (_safe_divide(minus_dm.rolling(14, min_periods=1).sum(), tr14) * 100).fillna(0)
    dx = (_safe_divide((df["plus_di14"] - df["minus_di14"]).abs(), df["plus_di14"] + df["minus_di14"]) * 100).fillna(0)
    df["adx14"] = dx.rolling(14, min_periods=1).mean()
    df["aroon_up25"] = high.rolling(25, min_periods=1).apply(lambda values: _aroon_position(values, True), raw=True)
    df["aroon_down25"] = low.rolling(25, min_periods=1).apply(lambda values: _aroon_position(values, False), raw=True)
    df["aroon_oscillator25"] = df["aroon_up25"] - df["aroon_down25"]
    ema_diff = close.diff().ewm(span=25, adjust=False).mean()
    abs_ema_diff = close.diff().abs().ewm(span=25, adjust=False).mean()
    df["tsi"] = (_safe_divide(ema_diff.ewm(span=13, adjust=False).mean(), abs_ema_diff.ewm(span=13, adjust=False).mean()) * 100).fillna(0)
    bp = close - pd.concat([low, previous_close], axis=1).min(axis=1)
    tr_for_uo = pd.concat([high, previous_close], axis=1).max(axis=1) - pd.concat([low, previous_close], axis=1).min(axis=1)
    avg7 = _safe_divide(bp.rolling(7, min_periods=1).sum(), tr_for_uo.rolling(7, min_periods=1).sum())
    avg14 = _safe_divide(bp.rolling(14, min_periods=1).sum(), tr_for_uo.rolling(14, min_periods=1).sum())
    avg28 = _safe_divide(bp.rolling(28, min_periods=1).sum(), tr_for_uo.rolling(28, min_periods=1).sum())
    df["ultimate_oscillator"] = (100 * ((4 * avg7) + (2 * avg14) + avg28) / 7).fillna(50)

    tenkan_high = high.rolling(9, min_periods=1).max()
    tenkan_low = low.rolling(9, min_periods=1).min()
    kijun_high = high.rolling(26, min_periods=1).max()
    kijun_low = low.rolling(26, min_periods=1).min()
    senkou_b_high = high.rolling(52, min_periods=1).max()
    senkou_b_low = low.rolling(52, min_periods=1).min()
    df["ichimoku_tenkan"] = (tenkan_high + tenkan_low) / 2
    df["ichimoku_kijun"] = (kijun_high + kijun_low) / 2
    df["ichimoku_span_a"] = (df["ichimoku_tenkan"] + df["ichimoku_kijun"]) / 2
    df["ichimoku_span_b"] = (senkou_b_high + senkou_b_low) / 2
    df["ichimoku_cloud_top"] = pd.concat([df["ichimoku_span_a"], df["ichimoku_span_b"]], axis=1).max(axis=1)
    df["ichimoku_cloud_bottom"] = pd.concat([df["ichimoku_span_a"], df["ichimoku_span_b"]], axis=1).min(axis=1)

    supertrend = _calculate_supertrend(df, df["atr14"], period=10, multiplier=3.0)
    df = pd.concat([df, supertrend], axis=1)
    df = df.copy()

    for window in (20, 60, 120):
        df[f"high_{window}d"] = high.rolling(window, min_periods=1).max()
        df[f"low_{window}d"] = low.rolling(window, min_periods=1).min()
        df[f"drawdown_from_{window}d_high"] = (close / df[f"high_{window}d"] - 1) * 100
        df[f"bounce_from_{window}d_low"] = (close / df[f"low_{window}d"] - 1) * 100

    candle_range = (high - low).replace(0, np.nan)
    body = (close - open_price).abs()
    upper_wick = high - pd.concat([open_price, close], axis=1).max(axis=1)
    lower_wick = pd.concat([open_price, close], axis=1).min(axis=1) - low
    df["body_ratio"] = (body / candle_range).fillna(0)
    df["upper_wick_ratio"] = (upper_wick / candle_range).fillna(0)
    df["lower_wick_ratio"] = (lower_wick / candle_range).fillna(0)
    df["gap_up"] = open_price > previous_close * 1.01
    df["gap_down"] = open_price < previous_close * 0.99
    df["trading_value"] = close * volume
    df["is_bullish"] = close > open_price
    df["is_bearish"] = close < open_price
    df["doji"] = df["body_ratio"] <= 0.1
    df["hammer"] = (df["lower_wick_ratio"] >= 0.45) & (df["upper_wick_ratio"] <= 0.2) & (df["body_ratio"] <= 0.35)
    df["shooting_star"] = (df["upper_wick_ratio"] >= 0.45) & (df["lower_wick_ratio"] <= 0.2) & (df["body_ratio"] <= 0.35)
    df["bullish_engulfing"] = (
        (close > open_price)
        & (previous_close < df["open"].shift(1))
        & (close >= df["open"].shift(1))
        & (open_price <= previous_close)
    )
    df["bearish_engulfing"] = (
        (close < open_price)
        & (previous_close > df["open"].shift(1))
        & (open_price >= previous_close)
        & (close <= df["open"].shift(1))
    )
    df["inside_bar"] = (high < high.shift(1)) & (low > low.shift(1))
    df["outside_bar"] = (high > high.shift(1)) & (low < low.shift(1))
    df["close_cross_above_ma5"] = (close.shift(1) <= df["ma5"].shift(1)) & (close > df["ma5"])
    df["close_gap_to_ma5"] = (_safe_divide(close - df["ma5"], df["ma5"]) * 100).fillna(0)
    df["close_near_cross_ma5"] = (
        (close <= df["ma5"])
        & (df["close_gap_to_ma5"] >= -1.5)
        & (df["close_gap_to_ma5"] > df["close_gap_to_ma5"].shift(2).fillna(df["close_gap_to_ma5"] - 1))
    )

    for target in (20, 60, 120):
        ma5 = df["ma5"]
        target_ma = df[f"ma{target}"]
        gap = _safe_divide(ma5 - target_ma, target_ma).fillna(0)
        previous_gap = gap.shift(1)
        gap_3d_ago = gap.shift(3)
        df[f"ma5_gap_to_ma{target}"] = gap * 100
        df[f"ma5_cross_above_ma{target}"] = (previous_gap <= 0) & (gap > 0)
        df[f"ma5_near_cross_ma{target}"] = (
            (gap < 0)
            & (gap >= -0.018)
            & (gap > gap_3d_ago.fillna(gap - 1))
            & (ma5.diff(3) > 0)
            & (close > ma5)
        )
    cross_columns = [f"ma5_cross_above_ma{target}" for target in (20, 60, 120)]
    near_columns = [f"ma5_near_cross_ma{target}" for target in (20, 60, 120)]
    df["ma5_cross_count"] = df[cross_columns].sum(axis=1)
    df["ma5_near_cross_count"] = df[near_columns].sum(axis=1)
    df["ma5_cross_any"] = df["ma5_cross_count"] > 0
    df["ma5_near_cross_any"] = df["ma5_near_cross_count"] > 0

    return df.replace([np.inf, -np.inf], np.nan)


def latest_indicator_snapshot(frame: pd.DataFrame) -> dict[str, float | int | None]:
    if frame.empty:
        return {}
    latest = frame.iloc[-1]
    output: dict[str, float | int | None] = {}
    for key, value in latest.items():
        if key == "date":
            continue
        if pd.isna(value):
            output[key] = None
        elif isinstance(value, (np.integer, int)):
            output[key] = int(value)
        elif isinstance(value, (np.floating, float)):
            output[key] = round(float(value), 4)
        elif isinstance(value, (bool, np.bool_)):
            output[key] = int(bool(value))
    return output
