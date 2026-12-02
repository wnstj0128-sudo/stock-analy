from __future__ import annotations

from app.models.schemas import StockProfile


KNOWN_STOCKS: dict[str, StockProfile] = {
    "005930": StockProfile(symbol="005930", name="삼성전자", market="KOSPI", sector="반도체", theme="AI 반도체"),
    "000660": StockProfile(symbol="000660", name="SK하이닉스", market="KOSPI", sector="반도체", theme="HBM"),
    "035420": StockProfile(symbol="035420", name="NAVER", market="KOSPI", sector="인터넷", theme="AI/플랫폼"),
    "051910": StockProfile(symbol="051910", name="LG화학", market="KOSPI", sector="화학", theme="배터리 소재"),
    "068270": StockProfile(symbol="068270", name="셀트리온", market="KOSPI", sector="바이오", theme="바이오시밀러"),
    "AAPL": StockProfile(symbol="AAPL", name="Apple", market="NASDAQ", sector="Technology", theme="Consumer Devices"),
    "MSFT": StockProfile(symbol="MSFT", name="Microsoft", market="NASDAQ", sector="Technology", theme="Cloud/AI"),
    "NVDA": StockProfile(symbol="NVDA", name="NVIDIA", market="NASDAQ", sector="Technology", theme="AI Semiconductor"),
}


def infer_market(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if normalized.isdigit():
        return "KOSPI"
    return "NASDAQ"


def get_stock_profile(symbol: str) -> StockProfile:
    normalized = symbol.strip().upper()
    profile = KNOWN_STOCKS.get(normalized)
    if profile:
        return profile
    return StockProfile(
        symbol=normalized,
        name="종목명 조회 필요",
        market=infer_market(normalized),
        sector=None,
        theme=None,
    )
