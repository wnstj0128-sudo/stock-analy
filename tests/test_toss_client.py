from __future__ import annotations

import asyncio

from app.clients.toss_client import MockTossInvestClient
from app.models.schemas import PaperOrderRequest


def test_mock_client_returns_quote_and_candles() -> None:
    async def run() -> None:
        client = MockTossInvestClient()
        quote = await client.get_current_price("005930")
        candles = await client.get_candles("005930", days=40)
        assert quote.symbol == "005930"
        assert quote.price > 0
        assert len(candles) == 40
        assert candles[-1].close > 0

    asyncio.run(run())


def test_mock_client_records_paper_order() -> None:
    async def run() -> None:
        client = MockTossInvestClient()
        response = await client.place_paper_order(
            PaperOrderRequest(symbol="005930", side="interest", quantity=1, price=70000)
        )
        assert response.accepted is True
        assert response.mode == "paper"

    asyncio.run(run())
