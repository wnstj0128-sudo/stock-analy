from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


SignalLabel = Literal["관심", "관망", "주의", "위험"]


class PriceQuote(BaseModel):
    symbol: str
    price: float
    change_rate: float = 0.0
    volume: int = 0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: Literal["mock", "toss"] = "mock"


class Candle(BaseModel):
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class ScoreDetail(BaseModel):
    score: float = Field(ge=0, le=100)
    probability: float = Field(ge=0, le=1)
    reasons: list[str] = Field(default_factory=list)


class PatternScores(BaseModel):
    pullback: ScoreDetail
    rebound: ScoreDetail
    bottom: ScoreDetail
    ma5_breakout: ScoreDetail
    ma5_prebreakout: ScoreDetail
    price_breakout: ScoreDetail
    volatility_squeeze: ScoreDetail
    momentum_trend: ScoreDetail
    volume_accumulation: ScoreDetail
    ichimoku_bullish: ScoreDetail
    mean_reversion: ScoreDetail


class RiskScores(BaseModel):
    trend_reversal: ScoreDetail
    overheated: ScoreDetail
    breakdown: ScoreDetail


class ForecastResult(BaseModel):
    next_1d_return_prediction: float = 0.0
    next_5d_return_prediction: float = 0.0
    volatility_prediction: float = 0.0
    direction_probability: float = 0.5


class RagAnalysis(BaseModel):
    sentiment_score: float = 0.0
    positive_reasons: list[str] = Field(default_factory=list)
    negative_reasons: list[str] = Field(default_factory=list)
    key_events: list[str] = Field(default_factory=list)
    source_links: list[str] = Field(default_factory=list)
    source: Literal["rule-based", "llm", "disabled"] = "rule-based"


class EnsembleSignal(BaseModel):
    interest_probability: float = Field(ge=0, le=1)
    watch_probability: float = Field(ge=0, le=1)
    risk_probability: float = Field(ge=0, le=1)
    final_signal: SignalLabel
    reasons: list[str] = Field(default_factory=list)
    invalidation_price: float | None = None
    loss_limit_candidate: float | None = None
    target_candidate: float | None = None
    notice: str = "모든 신호는 확률 기반 참고 정보입니다."


class AnalysisResponse(BaseModel):
    symbol: str
    quote: PriceQuote
    indicators: dict[str, float | int | None]
    pattern_scores: PatternScores
    risk_scores: RiskScores
    forecast: ForecastResult
    rag: RagAnalysis
    signal: EnsembleSignal
    recent_candles: list[Candle]


class ScreenerRequest(BaseModel):
    symbols: list[str] = Field(default_factory=list)
    condition: Literal[
        "pullback",
        "rebound",
        "bottom",
        "ma5_breakout",
        "ma5_prebreakout",
        "price_breakout",
        "volatility_squeeze",
        "momentum_trend",
        "volume_accumulation",
        "ichimoku_bullish",
        "mean_reversion",
    ] = "pullback"
    min_trading_value: float = 0
    rsi_min: float = 0
    rsi_max: float = 100
    ma_alignment: bool = False
    ma_period: int = Field(default=5, ge=2, le=120)
    price_basis: Literal["close"] = "close"
    confirm_previous: bool = True
    require_volume_increase: bool = True
    volume_ma_period: int = Field(default=5, ge=2, le=60)
    prefer_above_ma20: bool = True
    rsi_warning_level: float = Field(default=70, ge=50, le=95)


class StockProfile(BaseModel):
    symbol: str
    name: str
    market: str
    sector: str | None = None
    theme: str | None = None


class ConditionCheck(BaseModel):
    title: str
    summary: str
    passed: bool
    status: Literal["pass", "warn", "fail", "info"] = "info"
    actual: str | None = None
    benchmark: str | None = None
    detail: str | None = None


class ScreenerRow(BaseModel):
    symbol: str
    name: str = "종목명 조회 필요"
    market: str = ""
    sector: str | None = None
    theme: str | None = None
    condition: str
    score: float
    probability: float
    close: float
    change_rate: float = 0
    volume: int = 0
    rsi14: float | None = None
    trading_value: float = 0
    verdict: str = "관찰"
    score_tone: Literal["strong", "watch", "weak"] = "watch"
    passed_conditions: list[str] = Field(default_factory=list)
    warning_conditions: list[str] = Field(default_factory=list)
    condition_checks: list[ConditionCheck] = Field(default_factory=list)
    data_date: str | None = None
    data_source: str = "toss"
    chart_points: list[dict[str, Any]] = Field(default_factory=list)
    breakout_marker: dict[str, Any] | None = None
    reasons: list[str] = Field(default_factory=list)


class BacktestRequest(BaseModel):
    symbol: str = "005930"
    start_date: date | None = None
    end_date: date | None = None
    strategy: Literal[
        "pullback",
        "rebound",
        "bottom",
        "breakdown",
        "ma5_breakout",
        "ma5_prebreakout",
        "price_breakout",
        "volatility_squeeze",
        "momentum_trend",
        "volume_accumulation",
        "ichimoku_bullish",
        "mean_reversion",
    ] = "pullback"
    hold_days: int = Field(default=5, ge=1, le=60)


class BacktestResult(BaseModel):
    symbol: str
    strategy: str
    total_trades: int
    win_rate: float
    average_return: float
    cumulative_return: float
    mdd: float
    payoff_ratio: float
    average_holding_days: float
    trades: list[dict[str, float | str | int]]
    saved_json: str | None = None
    saved_csv: str | None = None


class PaperOrderRequest(BaseModel):
    symbol: str
    side: Literal["interest", "reduce", "exit"]
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)


class PaperOrderResponse(BaseModel):
    accepted: bool
    mode: Literal["paper"]
    message: str
    order: PaperOrderRequest
