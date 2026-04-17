"""
stocks.py — Fetch stock prices, day % change, and week % change via yfinance.

All fetches are synchronous and isolated per ticker so one failure never blocks others.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import yfinance as yf

logger = logging.getLogger(__name__)


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class StockData:
    ticker: str
    price: Optional[float]           = None
    day_change_pct: Optional[float]  = None
    week_change_pct: Optional[float] = None
    error: Optional[str]             = None

    @property
    def is_valid(self) -> bool:
        return self.price is not None and self.error is None

    def log_line(self) -> str:
        if not self.is_valid:
            return f"{self.ticker:8s}  FAILED — {self.error or 'no data'}"
        day  = f"{self.day_change_pct:+.2f}%"  if self.day_change_pct  is not None else "N/A"
        week = f"{self.week_change_pct:+.2f}%" if self.week_change_pct is not None else "N/A"
        return f"{self.ticker:8s}  ${self.price:>9.2f}  day: {day:>8s}  week: {week:>8s}"


# ── Fetch one ticker ──────────────────────────────────────────────────────────

def fetch_stock(ticker: str) -> StockData:
    """
    Fetch price, day-over-day %, and week-over-week % for a single ticker.

    Uses the last 8 calendar days of close prices so there are always
    enough trading days even across weekends / holidays.
    """
    logger.debug(f"Fetching {ticker}…")
    try:
        t    = yf.Ticker(ticker)
        hist = t.history(period="8d")

        if hist.empty:
            logger.warning(f"{ticker}: yfinance returned empty history")
            return StockData(ticker=ticker, error="no data returned")

        closes = hist["Close"].dropna()
        n      = len(closes)

        if n < 1:
            return StockData(ticker=ticker, error="no close prices")

        current = float(closes.iloc[-1])

        # Day change — compare to previous close
        day_pct: Optional[float] = None
        if n >= 2:
            prev    = float(closes.iloc[-2])
            day_pct = round(((current - prev) / prev) * 100, 2)
        else:
            logger.debug(f"{ticker}: only {n} close(s), skipping day % change")

        # Week change — compare to close ~5 trading days ago
        week_pct: Optional[float] = None
        if n >= 5:
            week_ago  = float(closes.iloc[-5])
            week_pct  = round(((current - week_ago) / week_ago) * 100, 2)
        elif n >= 2:
            oldest   = float(closes.iloc[0])
            week_pct = round(((current - oldest) / oldest) * 100, 2)
            logger.debug(f"{ticker}: only {n} closes — week % uses oldest available")

        stock = StockData(
            ticker=ticker,
            price=round(current, 2),
            day_change_pct=day_pct,
            week_change_pct=week_pct,
        )
        logger.debug(stock.log_line())
        return stock

    except Exception as exc:
        logger.error(f"{ticker}: fetch raised {type(exc).__name__}: {exc}")
        return StockData(ticker=ticker, error=str(exc))


# ── Fetch many tickers ────────────────────────────────────────────────────────

def fetch_all_stocks(tickers: List[str]) -> Dict[str, StockData]:
    """
    Fetch every ticker in the list. Returns a dict keyed by ticker symbol.
    Failures are recorded in StockData.error and do not raise.
    """
    logger.info(f"Fetching {len(tickers)} tickers…")
    results: Dict[str, StockData] = {}

    for ticker in tickers:
        results[ticker] = fetch_stock(ticker)

    n_ok    = sum(1 for s in results.values() if s.is_valid)
    n_fail  = len(results) - n_ok
    logger.info(f"Stock fetch complete — {n_ok} OK, {n_fail} failed")
    if n_fail:
        failed = [t for t, s in results.items() if not s.is_valid]
        logger.warning(f"Failed tickers: {failed}")

    return results


# ── Fetch market indices ───────────────────────────────────────────────────────

def fetch_indices() -> Dict[str, StockData]:
    """
    Fetch S&P 500, Nasdaq, Dow Jones.
    Returns a dict keyed by human-readable name (e.g. 'S&P 500').
    """
    from config import INDEX_SYMBOLS  # avoid circular import at module level

    logger.info("Fetching market indices…")
    results: Dict[str, StockData] = {}

    for symbol, name in INDEX_SYMBOLS.items():
        data        = fetch_stock(symbol)
        data.ticker = name          # swap "^GSPC" → "S&P 500" for display
        results[name] = data
        logger.debug(f"  {data.log_line()}")

    n_ok = sum(1 for s in results.values() if s.is_valid)
    logger.info(f"Index fetch complete — {n_ok}/{len(results)} OK")
    return results
