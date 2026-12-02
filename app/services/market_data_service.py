from __future__ import annotations

from app.clients.toss_client import MarketDataClient
from app.models.schemas import AnalysisResponse, Candle, PriceQuote
from app.services.indicator_service import calculate_indicators, candles_to_frame, latest_indicator_snapshot
from app.services.ml_service import MLService
from app.services.pattern_service import evaluate_patterns
from app.services.rag_service import RAGAnalyzer
from app.services.risk_service import evaluate_risks
from app.services.signal_service import compose_signal


class MarketDataService:
    def __init__(
        self,
        client: MarketDataClient,
        ml_service: MLService | None = None,
        rag_analyzer: RAGAnalyzer | None = None,
    ) -> None:
        self.client = client
        self.ml_service = ml_service or MLService()
        self.rag_analyzer = rag_analyzer or RAGAnalyzer()

    async def quote(self, symbol: str) -> PriceQuote:
        return await self.client.get_current_price(symbol)

    async def candles(self, symbol: str, days: int = 180) -> list[Candle]:
        return await self.client.get_candles(symbol, days=days)

    async def analyze(self, symbol: str, days: int = 180) -> AnalysisResponse:
        candles = await self.candles(symbol, days=days)
        frame = calculate_indicators(candles_to_frame(candles))
        quote = await self.quote(symbol)
        pattern_scores = evaluate_patterns(frame)
        risk_scores = evaluate_risks(frame)
        forecast = self.ml_service.forecast(frame)
        rag = self.rag_analyzer.analyze(symbol=symbol)
        model_probabilities = self.ml_service.model_probabilities(frame)
        signal = compose_signal(frame, pattern_scores, risk_scores, forecast, rag, model_probabilities)
        return AnalysisResponse(
            symbol=symbol,
            quote=quote,
            indicators=latest_indicator_snapshot(frame),
            pattern_scores=pattern_scores,
            risk_scores=risk_scores,
            forecast=forecast,
            rag=rag,
            signal=signal,
            recent_candles=candles[-10:],
        )
