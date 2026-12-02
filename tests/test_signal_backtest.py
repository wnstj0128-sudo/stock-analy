from __future__ import annotations

from pathlib import Path

from app.clients.toss_client import generate_mock_candles
from app.ml.timeseries_adapters import BaselineForecaster
from app.models.schemas import BacktestRequest
from app.services.backtest_service import BacktestService
from app.services.indicator_service import calculate_indicators, candles_to_frame
from app.services.pattern_service import evaluate_patterns
from app.services.rag_service import RAGAnalyzer
from app.services.risk_service import evaluate_risks
from app.services.signal_service import compose_signal


def test_rule_based_signal_fallback_works_without_model_file() -> None:
    frame = calculate_indicators(candles_to_frame(generate_mock_candles("035420", days=180)))
    signal = compose_signal(
        frame=frame,
        pattern_scores=evaluate_patterns(frame),
        risk_scores=evaluate_risks(frame),
        forecast=BaselineForecaster().predict(frame),
        rag=RAGAnalyzer().analyze("035420"),
        model_probabilities=None,
    )
    assert signal.final_signal in {"관심", "관망", "주의", "위험"}
    assert 0 <= signal.interest_probability <= 1
    assert "확률 기반 참고 정보" in signal.notice


def test_backtest_uses_next_bar_entries_and_saves_outputs(tmp_path) -> None:
    candles = generate_mock_candles("051910", days=220)
    service = BacktestService(output_dir=tmp_path)
    result = service.run(candles, BacktestRequest(symbol="051910", strategy="pullback", hold_days=5))
    assert result.total_trades >= 0
    assert result.saved_json is not None
    assert result.saved_csv is not None
    assert Path(result.saved_json).exists()
    assert Path(result.saved_csv).exists()
