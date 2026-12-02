from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Protocol

try:
    import httpx
except ImportError:  # pragma: no cover - dependency is declared in requirements
    httpx = None

from app.config import Settings
from app.models.schemas import Candle, PaperOrderRequest, PaperOrderResponse, PriceQuote
from app.security import assert_credentials_or_raise, safe_log_context


class MarketDataClient(Protocol):
    async def get_current_price(self, symbol: str) -> PriceQuote:
        ...

    async def get_candles(self, symbol: str, days: int = 180) -> list[Candle]:
        ...

    async def get_account(self) -> dict[str, Any]:
        ...

    async def get_positions(self) -> list[dict[str, Any]]:
        ...

    async def place_paper_order(self, order: PaperOrderRequest) -> PaperOrderResponse:
        ...


class TossInvestClient:
    """Adapter boundary for Toss Securities Open API.

    Official endpoint details were not verifiable from public sources in this
    workspace. Keep this class as the single integration point and update the
    TODO endpoint paths after checking the latest official OpenAPI spec.
    """

    def __init__(self, settings: Settings, base_url: str = "https://openapi.tossinvest.com") -> None:
        self.settings = settings
        self.base_url = base_url.rstrip("/")
        self._access_token: str | None = None
        self._token_expires_at: datetime | None = None

    async def _get_access_token(self) -> str:
        assert_credentials_or_raise(
            self.settings.tossinvest_client_id,
            self.settings.tossinvest_client_secret,
        )
        if self._access_token and self._token_expires_at and datetime.now(timezone.utc) < self._token_expires_at:
            return self._access_token

        payload = {
            "grant_type": "client_credentials",
            "client_id": self.settings.tossinvest_client_id,
            "client_secret": self.settings.tossinvest_client_secret,
        }
        safe_log_context(event="toss_token_request", payload=payload)

        # TODO: Replace path and response shape with the official Toss Securities
        # Open API spec. Tokens must stay in memory only.
        if httpx is None:
            raise RuntimeError("httpx 패키지가 필요합니다")

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f"{self.base_url}/oauth2/token", data=payload)
            response.raise_for_status()
            data = response.json()

        token = data.get("access_token")
        if not token:
            raise RuntimeError("토큰 응답을 확인할 수 없습니다")
        expires_in = int(data.get("expires_in", 1800))
        self._access_token = token
        self._token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=max(expires_in - 60, 60))
        return token

    async def _authorized_headers(self) -> dict[str, str]:
        token = await self._get_access_token()
        return {"Authorization": f"Bearer {token}"}

    async def get_current_price(self, symbol: str) -> PriceQuote:
        await self._authorized_headers()
        # TODO: Implement after confirming official current-price endpoint.
        raise NotImplementedError("공식 현재가 엔드포인트 확인 후 구현 예정입니다")

    async def get_candles(self, symbol: str, days: int = 180) -> list[Candle]:
        await self._authorized_headers()
        # TODO: Implement after confirming official candle endpoint.
        raise NotImplementedError("공식 캔들 엔드포인트 확인 후 구현 예정입니다")

    async def get_account(self) -> dict[str, Any]:
        if not self.settings.account_ready:
            return {"available": False}
        await self._authorized_headers()
        # TODO: Implement after confirming official account endpoint.
        raise NotImplementedError("공식 계좌 엔드포인트 확인 후 구현 예정입니다")

    async def get_positions(self) -> list[dict[str, Any]]:
        if not self.settings.account_ready:
            return []
        await self._authorized_headers()
        # TODO: Implement after confirming official positions endpoint.
        raise NotImplementedError("공식 보유 종목 엔드포인트 확인 후 구현 예정입니다")

    async def place_paper_order(self, order: PaperOrderRequest) -> PaperOrderResponse:
        return PaperOrderResponse(
            accepted=True,
            mode="paper",
            message="모의 거래 요청으로 기록되었습니다",
            order=order,
        )

    async def place_live_order(self, _: PaperOrderRequest) -> None:
        raise NotImplementedError("실거래 주문은 interface만 제공됩니다")


class MockTossInvestClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings

    async def get_current_price(self, symbol: str) -> PriceQuote:
        candles = await self.get_candles(symbol, days=30)
        latest = candles[-1]
        previous = candles[-2]
        change_rate = (latest.close / previous.close - 1) * 100 if previous.close else 0.0
        return PriceQuote(
            symbol=symbol,
            price=round(latest.close, 2),
            change_rate=round(change_rate, 2),
            volume=latest.volume,
            source="mock",
        )

    async def get_candles(self, symbol: str, days: int = 180) -> list[Candle]:
        return generate_mock_candles(symbol=symbol, days=days)

    async def get_account(self) -> dict[str, Any]:
        return {"available": False, "mode": "mock"}

    async def get_positions(self) -> list[dict[str, Any]]:
        return []

    async def place_paper_order(self, order: PaperOrderRequest) -> PaperOrderResponse:
        return PaperOrderResponse(
            accepted=True,
            mode="paper",
            message="모의 거래 요청으로 기록되었습니다",
            order=order,
        )


def _symbol_seed(symbol: str) -> int:
    return sum(ord(char) for char in symbol) % 97


def generate_mock_candles(symbol: str, days: int = 180) -> list[Candle]:
    seed = _symbol_seed(symbol)
    today = date.today()
    base = 45_000 + seed * 620
    candles: list[Candle] = []
    previous_close = float(base)

    for index in range(days):
        current_date = today - timedelta(days=days - index - 1)
        trend = index * (18 + seed % 11)
        cycle = math.sin((index + seed) / 8) * (900 + seed * 6)
        shock = math.sin((index + seed) / 3.7) * 270
        close = max(1_000, base + trend + cycle + shock)
        open_price = previous_close * (1 + math.sin((index + seed) / 5.1) * 0.006)
        high = max(open_price, close) * (1 + 0.012 + abs(math.sin(index / 7)) * 0.008)
        low = min(open_price, close) * (1 - 0.012 - abs(math.cos(index / 9)) * 0.007)
        volume = int(700_000 + (seed * 12_000) + abs(math.sin(index / 6)) * 450_000)
        if index % 37 == 0:
            volume = int(volume * 1.8)
        candles.append(
            Candle(
                date=current_date,
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close, 2),
                volume=volume,
            )
        )
        previous_close = close
    return candles


def create_market_client(settings: Settings) -> MarketDataClient:
    if settings.credentials_ready:
        return TossInvestClient(settings=settings)
    return MockTossInvestClient(settings=settings)
