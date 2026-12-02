from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from app.config import DATA_DIR
from app.models.schemas import BacktestRequest, BacktestResult
from app.services.indicator_service import calculate_indicators, candles_to_frame
from app.services.pattern_service import (
    score_bottom,
    score_ichimoku_bullish,
    score_ma5_breakout,
    score_ma5_prebreakout,
    score_mean_reversion,
    score_momentum_trend,
    score_price_breakout,
    score_pullback,
    score_rebound,
    score_volatility_squeeze,
    score_volume_accumulation,
)
from app.services.risk_service import score_breakdown


class BacktestService:
    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = output_dir or DATA_DIR / "processed"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(self, candles: list, request: BacktestRequest) -> BacktestResult:
        frame = calculate_indicators(candles_to_frame(candles))
        if request.start_date:
            frame = frame[frame["date"].dt.date >= request.start_date]
        if request.end_date:
            frame = frame[frame["date"].dt.date <= request.end_date]
        frame = frame.reset_index(drop=True)

        trades: list[dict[str, float | str | int]] = []
        min_history = 60
        threshold = 70
        index = min_history
        while index < len(frame) - request.hold_days - 1:
            history = frame.iloc[: index + 1].copy()
            score = self._strategy_score(history, request.strategy)
            if score >= threshold:
                entry_row = frame.iloc[index + 1]
                exit_index = min(index + 1 + request.hold_days, len(frame) - 1)
                exit_row = frame.iloc[exit_index]
                entry_price = float(entry_row["open"])
                exit_price = float(exit_row["close"])
                trade_return = (exit_price / entry_price - 1) if entry_price else 0.0
                trades.append(
                    {
                        "entry_date": str(entry_row["date"].date()),
                        "exit_date": str(exit_row["date"].date()),
                        "entry_price": round(entry_price, 2),
                        "exit_price": round(exit_price, 2),
                        "return": round(trade_return, 6),
                        "holding_days": int(exit_index - index - 1),
                        "score": round(score, 2),
                    }
                )
                index = exit_index
            else:
                index += 1

        result = self._summarize(request, trades)
        saved_json, saved_csv = self._save(result)
        result.saved_json = str(saved_json)
        result.saved_csv = str(saved_csv)
        return result

    def _strategy_score(self, history: pd.DataFrame, strategy: str) -> float:
        scorers = {
            "pullback": score_pullback,
            "rebound": score_rebound,
            "bottom": score_bottom,
            "breakdown": score_breakdown,
            "ma5_breakout": score_ma5_breakout,
            "ma5_prebreakout": score_ma5_prebreakout,
            "price_breakout": score_price_breakout,
            "volatility_squeeze": score_volatility_squeeze,
            "momentum_trend": score_momentum_trend,
            "volume_accumulation": score_volume_accumulation,
            "ichimoku_bullish": score_ichimoku_bullish,
            "mean_reversion": score_mean_reversion,
        }
        scorer = scorers.get(strategy)
        return scorer(history).score if scorer else 0.0

    def _summarize(self, request: BacktestRequest, trades: list[dict[str, float | str | int]]) -> BacktestResult:
        returns = [float(trade["return"]) for trade in trades]
        wins = [value for value in returns if value > 0]
        losses = [value for value in returns if value <= 0]
        cumulative = 1.0
        equity_curve = [1.0]
        for value in returns:
            cumulative *= 1 + value
            equity_curve.append(cumulative)
        mdd = self._max_drawdown(equity_curve)
        payoff_ratio = 0.0
        if wins and losses:
            payoff_ratio = (sum(wins) / len(wins)) / abs(sum(losses) / len(losses))
        elif wins:
            payoff_ratio = float("inf")
        average_holding = (
            sum(int(trade["holding_days"]) for trade in trades) / len(trades) if trades else 0.0
        )
        return BacktestResult(
            symbol=request.symbol,
            strategy=request.strategy,
            total_trades=len(trades),
            win_rate=round(len(wins) / len(trades), 4) if trades else 0.0,
            average_return=round(sum(returns) / len(returns), 6) if returns else 0.0,
            cumulative_return=round(cumulative - 1, 6),
            mdd=round(mdd, 6),
            payoff_ratio=round(payoff_ratio, 4) if payoff_ratio != float("inf") else payoff_ratio,
            average_holding_days=round(average_holding, 2),
            trades=trades,
        )

    def _max_drawdown(self, equity_curve: list[float]) -> float:
        peak = equity_curve[0] if equity_curve else 1.0
        drawdowns = []
        for value in equity_curve:
            peak = max(peak, value)
            drawdowns.append(value / peak - 1)
        return min(drawdowns) if drawdowns else 0.0

    def _save(self, result: BacktestResult) -> tuple[Path, Path]:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        base = f"backtest_{result.symbol}_{result.strategy}_{stamp}"
        json_path = self.output_dir / f"{base}.json"
        csv_path = self.output_dir / f"{base}.csv"
        json_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            fieldnames = ["entry_date", "exit_date", "entry_price", "exit_price", "return", "holding_days", "score"]
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(result.trades)
        return json_path, csv_path
