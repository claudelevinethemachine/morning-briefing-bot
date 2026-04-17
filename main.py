"""
main.py — Morning Briefing Bot entry point.

Usage:
  python main.py                  Normal run — fetches everything and sends email
  python main.py --dry-run        Full run, NO email sent, preview saved to /tmp
  python main.py --test           Alias for --dry-run
  python main.py --debug          Verbose DEBUG logging
  TEST_MODE=1 python main.py      Dry run via environment variable

Steps:
  0. Load config
  1. Fetch stocks (yfinance)
  2. Fetch market indices (yfinance)
  3. Fetch weather (wttr.in)
  4. Fetch news (Google News RSS)
  5. Build HTML email
  6. Send (or dry-run)
  7. Save HTML output file
"""

import argparse
import logging
import os
import sys
import traceback
from datetime import date
from pathlib import Path


# ── Logging setup — must happen before any module imports ────────────────────

def _setup_logging(debug: bool = False) -> None:
    level     = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)-7s] %(name)-18s  %(message)s",
        datefmt="%H:%M:%S",
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    logging.root.handlers.clear()
    logging.root.setLevel(level)
    logging.root.addHandler(handler)


_setup_logging()   # default level; overridden after args are parsed
logger = logging.getLogger("main")


# ── Output saver ─────────────────────────────────────────────────────────────

def _save_output_html(html: str) -> None:
    """Persist the generated HTML to the Outputs folder (or /tmp as fallback)."""
    import glob

    today    = date.today().strftime("%Y-%m-%d")
    filename = f"morning-briefing-{today}.html"

    # Prefer the mounted Outputs folder
    candidates = (
        glob.glob("/sessions/*/mnt/Outputs/")
        + glob.glob("/sessions/*/mnt/outputs/")
    )

    if candidates:
        out_dir = Path(candidates[0]) / "morning-briefing"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / filename
    else:
        out_path = Path("/tmp") / filename
        logger.debug("No mounted Outputs folder found — saving to /tmp")

    try:
        out_path.write_text(html, encoding="utf-8")
        logger.info(f"Output saved → {out_path}")
    except OSError as e:
        logger.warning(f"Could not save output file: {e}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> int:
    # ── Parse args ────────────────────────────────────────────────────────────
    parser = argparse.ArgumentParser(
        description="Morning Briefing Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Simulate full run without sending any email",
    )
    parser.add_argument(
        "--test", action="store_true",
        help="Alias for --dry-run",
    )
    parser.add_argument(
        "--debug", action="store_true",
        help="Enable verbose DEBUG logging",
    )
    args = parser.parse_args()

    # Re-configure logging now that we know the debug flag
    _setup_logging(debug=args.debug)

    test_mode = (
        args.dry_run
        or args.test
        or os.getenv("TEST_MODE", "").lower() in ("1", "true", "yes")
    )

    # ── Banner ────────────────────────────────────────────────────────────────
    logger.info("━" * 62)
    logger.info("  ☀️  Morning Briefing Bot")
    logger.info(f"  Date : {date.today().strftime('%A, %B %-d, %Y')}")
    logger.info(f"  Mode : {'🧪 DRY RUN (no email will be sent)' if test_mode else '🚀 LIVE'}")
    logger.info("━" * 62)

    # ── STEP 0 — Config ───────────────────────────────────────────────────────
    logger.info("[STEP 0] Loading configuration…")
    try:
        from config import load_config
        cfg = load_config(test_mode=test_mode)
    except (FileNotFoundError, ValueError) as e:
        logger.error(f"Config error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error loading config: {e}")
        logger.debug(traceback.format_exc())
        return 1

    # ── STEP 1 — Stocks ───────────────────────────────────────────────────────
    logger.info("[STEP 1] Fetching stock data…")
    from stocks import fetch_all_stocks, fetch_indices

    all_tickers = cfg.priority_tickers + cfg.full_portfolio
    stocks      = fetch_all_stocks(all_tickers)

    logger.info("  Priority tickers:")
    for ticker in cfg.priority_tickers:
        s = stocks.get(ticker)
        if s:
            logger.info(f"    {s.log_line()}")

    # ── STEP 2 — Indices ──────────────────────────────────────────────────────
    logger.info("[STEP 2] Fetching market indices…")
    indices = fetch_indices()
    for name, s in indices.items():
        logger.info(f"    {s.log_line()}")

    # ── STEP 3 — Weather ──────────────────────────────────────────────────────
    logger.info("[STEP 3] Fetching weather for Chicago 60610…")
    from weather import fetch_weather
    weather = fetch_weather("60610")
    if not weather:
        logger.warning("  Weather unavailable — email will show placeholder")

    # ── STEP 4 — News ─────────────────────────────────────────────────────────
    logger.info("[STEP 4] Fetching news feeds…")
    from news import fetch_all_news
    news = fetch_all_news()

    # ── STEP 5 — Build HTML ───────────────────────────────────────────────────
    logger.info("[STEP 5] Building HTML email…")
    from formatter import build_html_email
    html = build_html_email(
        weather          = weather,
        indices          = indices,
        stocks           = stocks,
        news             = news,
        priority_tickers = cfg.priority_tickers,
        full_portfolio   = cfg.full_portfolio,
        test_mode        = test_mode,
    )

    # ── STEP 6 — Send (or dry-run) ────────────────────────────────────────────
    logger.info("[STEP 6] Sending email…")
    from email_sender import send_email
    success = send_email(
        html         = html,
        recipients   = cfg.recipients,
        from_address = cfg.from_address,
        api_key      = cfg.resend_api_key,
        test_mode    = test_mode,
    )

    # ── STEP 7 — Save output ──────────────────────────────────────────────────
    logger.info("[STEP 7] Saving output HTML…")
    _save_output_html(html)

    # ── Done ──────────────────────────────────────────────────────────────────
    if success:
        logger.info("━" * 62)
        logger.info("  ✅  Complete")
        logger.info("━" * 62)
        return 0
    else:
        logger.error("━" * 62)
        logger.error("  ❌  Completed with send errors — check logs above")
        logger.error("━" * 62)
        return 1


if __name__ == "__main__":
    sys.exit(main())
