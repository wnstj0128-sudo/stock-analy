from __future__ import annotations

import csv
import io
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.clients.toss_client import create_market_client
from app.config import ROOT_DIR, get_settings
from app.models.database import init_db
from app.models.schemas import BacktestRequest, PaperOrderRequest, ScreenerRequest, ScreenerRow
from app.services.backtest_service import BacktestService
from app.services.indicator_service import calculate_indicators, candles_to_frame
from app.services.market_data_service import MarketDataService
from app.services.pattern_service import CONDITION_LABELS, evaluate_patterns
from app.services.screener_service import build_screener_row
from app.services.stock_metadata_service import get_stock_profile
from app.services.strategy_preset_service import STRATEGY_PRESETS, TERM_HELP


settings = get_settings()
client = create_market_client(settings)
market_service = MarketDataService(client=client)
backtest_service = BacktestService()

DATA_UNAVAILABLE_MESSAGE = "실제 데이터를 불러올 수 없습니다. Toss API 연결 상태를 확인해주세요."


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Stock AI Analyzer", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT_DIR / "app" / "static"), name="static")
templates = Jinja2Templates(directory=ROOT_DIR / "app" / "templates")


@app.get("/")
async def dashboard(request: Request, symbol: str = Query(default="")):
    analysis = None
    data_message = DATA_UNAVAILABLE_MESSAGE
    requested_symbol = symbol.strip().upper()
    profile = get_stock_profile(requested_symbol) if requested_symbol else None
    if requested_symbol and _actual_data_configured():
        analysis, data_message = await _safe_analyze(requested_symbol)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "analysis": analysis,
            "profile": profile,
            "symbol": requested_symbol,
            "data_unavailable": analysis is None,
            "data_message": data_message,
            "settings": settings,
            "active": "dashboard",
        },
    )


@app.get("/realtime")
async def realtime(request: Request, symbols: str = Query(default="")):
    items = []
    profiles = {}
    data_message = DATA_UNAVAILABLE_MESSAGE
    if _actual_data_configured():
        for symbol in _parse_symbols(symbols):
            analysis, item_message = await _safe_analyze(symbol)
            if analysis:
                items.append(analysis)
                profiles[analysis.symbol] = get_stock_profile(analysis.symbol)
            data_message = item_message
    return templates.TemplateResponse(
        request,
        "realtime.html",
        {
            "items": items,
            "profiles": profiles,
            "symbols": symbols,
            "data_unavailable": not items,
            "data_message": data_message,
            "settings": settings,
            "active": "realtime",
        },
    )


@app.get("/screener")
async def screener(
    request: Request,
    symbols: str = Query(default=""),
    condition: str = Query(default="ma5_breakout"),
    min_trading_value: float = Query(default=0),
    rsi_min: float = Query(default=0),
    rsi_max: float = Query(default=100),
    ma_alignment: bool = Query(default=False),
    ma_period: int = Query(default=5),
    confirm_previous: bool = Query(default=True),
    require_volume_increase: bool = Query(default=True),
    volume_ma_period: int = Query(default=5),
    prefer_above_ma20: bool = Query(default=True),
    rsi_warning_level: float = Query(default=70),
):
    payload = ScreenerRequest(
        symbols=_parse_symbols(symbols),
        condition=condition,  # type: ignore[arg-type]
        min_trading_value=min_trading_value,
        rsi_min=rsi_min,
        rsi_max=rsi_max,
        ma_alignment=ma_alignment,
        ma_period=ma_period,
        confirm_previous=confirm_previous,
        require_volume_increase=require_volume_increase,
        volume_ma_period=volume_ma_period,
        prefer_above_ma20=prefer_above_ma20,
        rsi_warning_level=rsi_warning_level,
    )
    rows, data_message = await _collect_screener_rows(payload)
    return templates.TemplateResponse(
        request,
        "screener.html",
        {
            "rows": rows,
            "symbols": symbols,
            "condition": condition,
            "min_trading_value": min_trading_value,
            "rsi_min": rsi_min,
            "rsi_max": rsi_max,
            "ma_alignment": ma_alignment,
            "ma_period": ma_period,
            "confirm_previous": confirm_previous,
            "require_volume_increase": require_volume_increase,
            "volume_ma_period": volume_ma_period,
            "prefer_above_ma20": prefer_above_ma20,
            "rsi_warning_level": rsi_warning_level,
            "data_unavailable": bool(data_message),
            "data_message": data_message,
            "condition_labels": CONDITION_LABELS,
            "strategy_presets": STRATEGY_PRESETS,
            "term_help": TERM_HELP,
            "rows_json": [row.model_dump(mode="json") for row in rows],
            "active": "screener",
        },
    )


@app.get("/backtest")
async def backtest_page(
    request: Request,
    symbol: str = Query(default=""),
    strategy: str = Query(default="pullback"),
    hold_days: int = Query(default=5),
    run: bool = Query(default=False),
):
    result = None
    data_message = None
    if run and not _actual_data_configured():
        data_message = DATA_UNAVAILABLE_MESSAGE
    elif run:
        candles = await market_service.candles(symbol, days=260)
        result = backtest_service.run(
            candles,
            BacktestRequest(symbol=symbol, strategy=strategy, hold_days=hold_days),  # type: ignore[arg-type]
        )
    return templates.TemplateResponse(
        request,
        "backtest.html",
        {
            "symbol": symbol,
            "strategy": strategy,
            "hold_days": hold_days,
            "result": result,
            "data_unavailable": bool(data_message),
            "data_message": data_message,
            "condition_labels": CONDITION_LABELS,
            "active": "backtest",
        },
    )


@app.get("/api/analyze/{symbol}")
async def api_analyze(symbol: str):
    analysis, data_message = await _safe_analyze(symbol)
    if not analysis:
        raise HTTPException(status_code=503, detail=data_message)
    return analysis


@app.get("/api/health")
async def api_health():
    return {
        "status": "ok",
        "service": "Stock AI Analyzer",
        "actual_data_configured": settings.credentials_ready,
        "account_configured": settings.account_ready,
        "trading_enabled": settings.toss_enable_trading,
        "data_unavailable_message": DATA_UNAVAILABLE_MESSAGE,
        "mobile": {
            "debug_base_url_hint": "http://10.0.2.2:8000",
            "device_base_url_hint": "http://<PC-LAN-IP>:8000",
            "screener_endpoint": "/api/screener",
        },
    }


@app.get("/api/realtime")
async def api_realtime(symbols: str = Query(default="005930,000660,035420")):
    if not _actual_data_configured():
        raise HTTPException(status_code=503, detail=DATA_UNAVAILABLE_MESSAGE)
    items = []
    for symbol in _parse_symbols(symbols):
        analysis, _ = await _safe_analyze(symbol)
        if analysis:
            items.append(analysis)
    return items


@app.get("/api/ma5-crossovers")
async def api_ma5_crossovers(symbols: str = Query(default="005930,000660,035420,051910,068270")):
    if not _actual_data_configured():
        raise HTTPException(status_code=503, detail=DATA_UNAVAILABLE_MESSAGE)
    parsed = _parse_symbols(symbols)
    breakout, _ = await _collect_screener_rows(ScreenerRequest(symbols=parsed, condition="ma5_breakout"))
    prebreakout, _ = await _collect_screener_rows(ScreenerRequest(symbols=parsed, condition="ma5_prebreakout"))
    return {
        "breakout": breakout,
        "prebreakout": prebreakout,
        "notice": "모든 신호는 확률 기반 참고 정보입니다.",
    }


@app.post("/api/screener")
async def api_screener(request: ScreenerRequest):
    rows, data_message = await _collect_screener_rows(request)
    if data_message:
        raise HTTPException(status_code=503, detail=data_message)
    return rows


@app.get("/api/screener.csv")
async def screener_csv(
    symbols: str = Query(default="005930,000660,035420,051910,068270"),
    condition: str = Query(default="pullback"),
):
    rows, data_message = await _collect_screener_rows(
        ScreenerRequest(symbols=_parse_symbols(symbols), condition=condition)  # type: ignore[arg-type]
    )
    if data_message:
        raise HTTPException(status_code=503, detail=data_message)
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "rank",
            "name",
            "symbol",
            "market",
            "sector",
            "condition",
            "score",
            "verdict",
            "close",
            "change_rate",
            "volume",
            "passed_conditions",
            "warning_conditions",
        ],
    )
    writer.writeheader()
    for rank, row in enumerate(rows, start=1):
        data = row.model_dump()
        writer.writerow(
            {
                "rank": rank,
                "name": row.name,
                "symbol": row.symbol,
                "market": row.market,
                "sector": row.sector or "",
                "condition": CONDITION_LABELS.get(row.condition, row.condition),
                "score": row.score,
                "verdict": row.verdict,
                "close": row.close,
                "change_rate": row.change_rate,
                "volume": row.volume,
                "passed_conditions": " | ".join(row.passed_conditions),
                "warning_conditions": " | ".join(row.warning_conditions),
            }
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=screener.csv"},
    )


@app.post("/api/backtest")
async def api_backtest(request: BacktestRequest):
    if not _actual_data_configured():
        raise HTTPException(status_code=503, detail=DATA_UNAVAILABLE_MESSAGE)
    candles = await market_service.candles(request.symbol, days=300)
    return backtest_service.run(candles, request)


@app.post("/api/paper-orders")
async def paper_order(order: PaperOrderRequest):
    if not settings.toss_enable_trading:
        raise HTTPException(status_code=403, detail="모의 거래 UI가 비활성화되어 있습니다")
    return await client.place_paper_order(order)


async def _collect_screener_rows(request: ScreenerRequest) -> tuple[list[ScreenerRow], str | None]:
    rows: list[ScreenerRow] = []
    if not _actual_data_configured():
        return rows, DATA_UNAVAILABLE_MESSAGE
    failures = 0
    for symbol in request.symbols:
        try:
            candles = await market_service.candles(symbol, days=220)
            quote = await market_service.quote(symbol)
        except Exception:
            failures += 1
            continue
        if quote.source != "toss":
            failures += 1
            continue
        frame = calculate_indicators(candles_to_frame(candles))
        pattern_scores = evaluate_patterns(frame)
        score_detail = getattr(pattern_scores, request.condition)
        latest = frame.iloc[-1]
        rsi14 = latest.get("rsi14")
        trading_value = float(latest.get("trading_value") or 0)
        ma_ok = True
        if request.ma_alignment:
            ma20 = float(latest.get("ma20") or 0)
            ma60 = float(latest.get("ma60") or 0)
            close = float(latest.get("close") or 0)
            ma_ok = close > ma20 > ma60
        if trading_value < request.min_trading_value:
            continue
        if rsi14 is not None and not (request.rsi_min <= float(rsi14) <= request.rsi_max):
            continue
        if not ma_ok:
            continue
        profile = get_stock_profile(symbol)
        row = build_screener_row(
            symbol=symbol,
            profile=profile,
            quote=quote,
            frame=frame,
            condition=request.condition,
            score=score_detail.score,
            probability=score_detail.probability,
            reasons=score_detail.reasons,
            request=request,
        )
        rows.append(row)
    data_message = DATA_UNAVAILABLE_MESSAGE if failures and not rows else None
    return sorted(rows, key=lambda row: row.score, reverse=True), data_message


def _parse_symbols(symbols: str) -> list[str]:
    parsed = [symbol.strip() for symbol in symbols.replace("\n", ",").split(",") if symbol.strip()]
    return parsed


def _actual_data_configured() -> bool:
    return settings.credentials_ready


async def _safe_analyze(symbol: str):
    if not _actual_data_configured():
        return None, DATA_UNAVAILABLE_MESSAGE
    try:
        analysis = await market_service.analyze(symbol)
    except Exception:
        return None, DATA_UNAVAILABLE_MESSAGE
    if analysis.quote.source != "toss":
        return None, DATA_UNAVAILABLE_MESSAGE
    return analysis, None
