from __future__ import annotations

import pandas as pd

from app.ml.ensemble import EnsembleModel
from app.ml.features import build_latest_features
from app.ml.timeseries_adapters import BaselineForecaster, TimeSeriesForecaster
from app.models.schemas import ForecastResult


class MLService:
    def __init__(
        self,
        forecaster: TimeSeriesForecaster | None = None,
        ensemble_model: EnsembleModel | None = None,
    ) -> None:
        self.forecaster = forecaster or BaselineForecaster()
        self.ensemble_model = ensemble_model or EnsembleModel()

    def forecast(self, frame: pd.DataFrame) -> ForecastResult:
        return self.forecaster.predict(frame)

    def model_probabilities(self, frame: pd.DataFrame) -> dict[str, float] | None:
        features = build_latest_features(frame)
        return self.ensemble_model.predict_probabilities(features)
