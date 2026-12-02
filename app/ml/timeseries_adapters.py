from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from app.models.schemas import ForecastResult


class TimeSeriesForecaster(ABC):
    @abstractmethod
    def predict(self, frame: pd.DataFrame) -> ForecastResult:
        raise NotImplementedError


class BaselineForecaster(TimeSeriesForecaster):
    def predict(self, frame: pd.DataFrame) -> ForecastResult:
        if len(frame) < 6:
            return ForecastResult()
        close = frame["close"].astype(float)
        returns = close.pct_change().dropna()
        recent = returns.tail(5)
        next_1d = float(recent.mean()) if not recent.empty else 0.0
        next_5d = float(next_1d * 5)
        volatility = float(returns.tail(20).std() or 0.0)
        direction_probability = 0.5 + max(min(next_5d * 4, 0.3), -0.3)
        return ForecastResult(
            next_1d_return_prediction=round(next_1d, 6),
            next_5d_return_prediction=round(next_5d, 6),
            volatility_prediction=round(volatility, 6),
            direction_probability=round(direction_probability, 4),
        )


class ChronosForecaster(TimeSeriesForecaster):
    def predict(self, frame: pd.DataFrame) -> ForecastResult:
        return BaselineForecaster().predict(frame)


class TimesFMForecaster(TimeSeriesForecaster):
    def predict(self, frame: pd.DataFrame) -> ForecastResult:
        return BaselineForecaster().predict(frame)


class TimeGPTForecaster(TimeSeriesForecaster):
    def predict(self, frame: pd.DataFrame) -> ForecastResult:
        return BaselineForecaster().predict(frame)
