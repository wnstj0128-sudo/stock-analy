from __future__ import annotations

from pathlib import Path

try:
    import joblib
except ImportError:  # pragma: no cover - dependency is declared in requirements
    joblib = None

from app.config import MODEL_DIR


MODEL_FILES = {
    "lightgbm": MODEL_DIR / "lightgbm_model.joblib",
    "xgboost": MODEL_DIR / "xgboost_model.joblib",
    "catboost": MODEL_DIR / "catboost_model.joblib",
}


class EnsembleModel:
    def __init__(self, model_paths: dict[str, Path] | None = None) -> None:
        self.model_paths = model_paths or MODEL_FILES
        self.models = self._load_models()

    def _load_models(self) -> dict[str, object]:
        models: dict[str, object] = {}
        for name, path in self.model_paths.items():
            if path.exists() and joblib is not None:
                models[name] = joblib.load(path)
        return models

    @property
    def is_ready(self) -> bool:
        return bool(self.models)

    def predict_probabilities(self, features: dict[str, float]) -> dict[str, float] | None:
        if not self.models or not features:
            return None
        ordered = [features[key] for key in sorted(features)]
        probabilities: list[float] = []
        for model in self.models.values():
            if hasattr(model, "predict_proba"):
                proba = model.predict_proba([ordered])[0]
                probabilities.append(float(proba[-1]))
        if not probabilities:
            return None
        interest = sum(probabilities) / len(probabilities)
        return {
            "interest_probability": round(interest, 4),
            "watch_probability": round(max(0.0, 1 - interest), 4),
            "risk_probability": round(max(0.0, 0.5 - interest / 2), 4),
        }
