from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
from fastapi.testclient import TestClient

import app.main as main
from app.models.schemas import PriceQuote, ScreenerRequest
from app.services.indicator_service import calculate_indicators
from app.services.screener_service import build_screener_row
from app.services.stock_metadata_service import get_stock_profile


def _frame_from_closes(closes: list[float], volumes: list[int] | None = None) -> pd.DataFrame:
    start = date(2026, 1, 1)
    volumes = volumes or [1000 for _ in closes]
    raw = pd.DataFrame(
        [
            {
                "date": start + timedelta(days=index),
                "open": close - 0.2,
                "high": close + 0.5,
                "low": close - 0.5,
                "close": close,
                "volume": volumes[index],
            }
            for index, close in enumerate(closes)
        ]
    )
    return calculate_indicators(raw)


def test_stock_code_is_displayed_with_name_market_and_sector() -> None:
    profile = get_stock_profile("005930")
    assert profile.name == "삼성전자"
    assert profile.symbol == "005930"
    assert profile.market == "KOSPI"
    assert profile.sector == "반도체"


def test_unknown_stock_does_not_display_code_only() -> None:
    profile = get_stock_profile("123456")
    assert profile.name == "종목명 조회 필요"
    assert profile.market == "KOSPI"


def test_ma5_breakout_matches_previous_and_current_values() -> None:
    passed = _frame_from_closes([10] * 20 + [12])
    already_above = _frame_from_closes([10] * 20 + [12, 14])
    not_above_today = _frame_from_closes([10] * 20 + [9])
    assert bool(passed.iloc[-1]["ma5_cross_above_ma20"]) is True
    assert bool(already_above.iloc[-1]["ma5_cross_above_ma20"]) is False
    assert bool(not_above_today.iloc[-1]["ma5_cross_above_ma20"]) is False


def test_detail_row_contains_actual_condition_values() -> None:
    frame = _frame_from_closes([10] * 20 + [12], [1000] * 20 + [2000])
    row = build_screener_row(
        symbol="005930",
        profile=get_stock_profile("005930"),
        quote=PriceQuote(symbol="005930", price=11, change_rate=2.5, volume=2000, source="toss"),
        frame=frame,
        condition="ma5_breakout",
        score=80,
        probability=0.8,
        reasons=[],
        request=ScreenerRequest(symbols=["005930"], condition="ma5_breakout"),
    )
    first_check = row.condition_checks[0]
    assert row.name == "삼성전자"
    assert first_check.title == "5일선이 20일선 돌파"
    assert "오늘 5일선" in (first_check.actual or "")
    assert "전일 5일선" in (first_check.benchmark or "")
    assert row.breakout_marker is not None


def test_sample_data_is_not_shown_in_operating_screen_without_toss(monkeypatch) -> None:
    monkeypatch.setattr(main.settings, "tossinvest_client_id", None)
    monkeypatch.setattr(main.settings, "tossinvest_client_secret", None)
    client = TestClient(main.app)
    response = client.get("/screener")
    assert response.status_code == 200
    assert "실제 데이터를 불러올 수 없습니다." in response.text
    assert "005930 · KOSPI" not in response.text


def test_condition_setting_changes_score_or_checks() -> None:
    frame = _frame_from_closes([10] * 20 + [12], [1000] * 20 + [2000])
    quote = PriceQuote(symbol="005930", price=11, change_rate=2.5, volume=2000, source="toss")
    with_volume = build_screener_row(
        symbol="005930",
        profile=get_stock_profile("005930"),
        quote=quote,
        frame=frame,
        condition="ma5_breakout",
        score=80,
        probability=0.8,
        reasons=[],
        request=ScreenerRequest(symbols=["005930"], condition="ma5_breakout", require_volume_increase=True),
    )
    without_volume = build_screener_row(
        symbol="005930",
        profile=get_stock_profile("005930"),
        quote=quote,
        frame=frame,
        condition="ma5_breakout",
        score=80,
        probability=0.8,
        reasons=[],
        request=ScreenerRequest(symbols=["005930"], condition="ma5_breakout", require_volume_increase=False),
    )
    assert with_volume.score != without_volume.score
    assert len(with_volume.condition_checks) != len(without_volume.condition_checks)


def test_mobile_scanner_cards_css_is_present() -> None:
    css = (main.ROOT_DIR / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert ".scanner-cards" in css
    assert ".scanner-table" in css
    assert "display: none;" in css
