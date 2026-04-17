"""
formatter.py — Build the full HTML morning briefing email.

All HTML generation lives here. The other modules hand off plain Python
dicts/dataclasses; this module turns them into a complete email body.
"""

import hashlib
import logging
from datetime import date
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Daily quote pool (deterministic rotation by date) ────────────────────────

QUOTES = [
    "The best time to plant a tree was 20 years ago. The second best time is now.",
    "Risk comes from not knowing what you're doing. — Warren Buffett",
    "The stock market is a device for transferring money from the impatient to the patient. — Warren Buffett",
    "An investment in knowledge pays the best interest. — Benjamin Franklin",
    "In the middle of every difficulty lies opportunity. — Albert Einstein",
    "You don't have to be great to start, but you have to start to be great.",
    "The secret to getting ahead is getting started. — Mark Twain",
    "Do what you can, with what you have, where you are. — Theodore Roosevelt",
    "It's not whether you're right or wrong, but how much money you make when you're right. — George Soros",
    "The harder I work, the luckier I get. — Samuel Goldwyn",
    "Price is what you pay. Value is what you get. — Warren Buffett",
    "Compound interest is the eighth wonder of the world. — Einstein (attr.)",
    "Be fearful when others are greedy, and greedy when others are fearful. — Warren Buffett",
    "Wide diversification is only required when investors do not understand what they are doing. — Buffett",
]


def _daily_quote() -> str:
    idx = int(hashlib.md5(date.today().isoformat().encode()).hexdigest(), 16) % len(QUOTES)
    return QUOTES[idx]


# ── Formatting helpers ────────────────────────────────────────────────────────

def _fmt_change(pct: Optional[float], flag_at: float = 2.0) -> str:
    """Return colored HTML for a % change value."""
    if pct is None:
        return '<span style="color:#666">N/A</span>'
    flag = " ⚠️" if abs(pct) >= flag_at else ""
    if pct > 0:
        return f'<span style="color:#4ade80">🟢▲&nbsp;{pct:.2f}%{flag}</span>'
    elif pct < 0:
        return f'<span style="color:#f87171">🔴▼&nbsp;{abs(pct):.2f}%{flag}</span>'
    else:
        return '<span style="color:#666">0.00%</span>'


def _fmt_price(price: Optional[float]) -> str:
    if price is None:
        return '<span style="color:#666">N/A</span>'
    return f"${price:,.2f}"


def _stock_row(ticker: str, data) -> str:
    """Single <tr> for a stock or index."""
    if not data.is_valid:
        na = '<span style="color:#555">N/A</span>'
        return (
            f'<tr><td style="font-weight:600;color:#ccc">{ticker}</td>'
            f'<td>{na}</td><td>{na}</td><td>{na}</td></tr>'
        )
    return (
        f'<tr><td style="font-weight:600;color:#e8e8e8">{ticker}</td>'
        f'<td style="color:#e8e8e8">{_fmt_price(data.price)}</td>'
        f'<td>{_fmt_change(data.day_change_pct)}</td>'
        f'<td>{_fmt_change(data.week_change_pct)}</td></tr>'
    )


def _yield_row(name: str, data) -> str:
    """Single <tr> for a Treasury yield — shows X.XX% instead of $X.XX."""
    if not data.is_valid:
        na = '<span style="color:#555">N/A</span>'
        return (
            f'<tr><td style="font-weight:600;color:#ccc">{name}</td>'
            f'<td>{na}</td><td>{na}</td><td>{na}</td></tr>'
        )
    # yfinance returns yield value as e.g. 4.25 meaning 4.25%
    yield_str = f'{data.price:.2f}%'
    return (
        f'<tr><td style="font-weight:600;color:#e8e8e8">{name}</td>'
        f'<td style="color:#e8e8e8">{yield_str}</td>'
        f'<td>{_fmt_change(data.day_change_pct)}</td>'
        f'<td>{_fmt_change(data.week_change_pct)}</td></tr>'
    )


# ── Section builders ──────────────────────────────────────────────────────────

def _weather_html(weather: Optional[dict]) -> str:
    if not weather:
        return '<p style="color:#888;font-size:13px;margin:0;">Weather data unavailable. Check wttr.in manually.</p>'

    return f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">Now</div>
        <div style="font-size:22px;font-weight:700;color:#fff;margin-top:4px;">{weather['temp_f']}°F</div>
        <div style="font-size:12px;color:#aaa;margin-top:3px;">{weather['condition']}</div>
      </div>
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">High / Low</div>
        <div style="font-size:18px;font-weight:700;color:#fff;margin-top:4px;">{weather['high_f']}° / {weather['low_f']}°</div>
        <div style="font-size:12px;color:#aaa;margin-top:3px;">Feels like {weather['feels_like_f']}°F</div>
      </div>
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">💧 Rain @ 8:30 AM</div>
        <div style="font-size:18px;font-weight:700;color:#fff;margin-top:4px;">{weather['precip_chance_morning']}%</div>
      </div>
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">💧 Rain @ 5:00 PM</div>
        <div style="font-size:18px;font-weight:700;color:#fff;margin-top:4px;">{weather['precip_chance_evening']}%</div>
      </div>
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">Wind</div>
        <div style="font-size:16px;font-weight:700;color:#fff;margin-top:4px;">{weather['wind_mph']} mph {weather['wind_dir']}</div>
      </div>
      <div style="background:#222;border-radius:8px;padding:12px;">
        <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px;">Humidity</div>
        <div style="font-size:18px;font-weight:700;color:#fff;margin-top:4px;">{weather['humidity']}%</div>
      </div>
    </div>
    """


def _stories_html(stories: List[dict], limit: int = 5) -> str:
    if not stories:
        return '<p style="color:#888;font-size:13px;margin:0;">No stories available.</p>'

    parts = []
    for story in stories[:limit]:
        title   = story.get("title", "Untitled")
        source  = story.get("source", "")
        summary = story.get("summary", "")

        src_tag = (
            f'&nbsp;<span style="font-size:11px;color:#666;">— {source}</span>'
            if source else ""
        )
        sum_tag = (
            f'<div style="color:#aaa;font-size:13px;line-height:1.55;margin-top:5px;">{summary}</div>'
            if summary else ""
        )
        parts.append(
            f'<div style="margin-bottom:14px;">'
            f'<div style="font-weight:600;color:#ffffff;font-size:14px;">{title}{src_tag}</div>'
            f'{sum_tag}'
            f'</div>'
        )

    return "\n".join(parts)


def _sports_html(news: Dict[str, List[dict]]) -> str:
    sections = []
    sport_map = [
        ("bears",   "🏈 Chicago Bears"),
        ("cubs",    "⚾ Chicago Cubs"),
        ("soccer",  "⚽ FC Barcelona / Premier League"),
        ("nba_nhl", "🏀🏒 NBA / NHL"),
    ]
    for key, label in sport_map:
        stories = news.get(key, [])
        if stories:
            sections.append(
                f'<div style="font-weight:700;color:#ccc;font-size:13px;'
                f'margin:14px 0 8px;">{label}</div>'
            )
            sections.append(_stories_html(stories, limit=3))

    return "\n".join(sections) if sections else '<p style="color:#888;font-size:13px;">No sports updates.</p>'


# ── Main builder ──────────────────────────────────────────────────────────────

def build_html_email(
    weather: Optional[dict],
    indices: dict,
    stocks: dict,
    news: Dict[str, List[dict]],
    priority_tickers: List[str],
    full_portfolio: List[str],
    test_mode: bool = False,
) -> str:
    """
    Compile all data into a complete, self-contained HTML email string.

    Args:
        weather:           Dict from weather.fetch_weather() or None.
        indices:           Dict[str, StockData] from stocks.fetch_indices().
        stocks:            Dict[str, StockData] from stocks.fetch_all_stocks().
        news:              Dict[str, List[dict]] from news.fetch_all_news().
        priority_tickers:  Tickers to always show at the top of the portfolio table.
        full_portfolio:    Remaining tickers shown below the divider.
        test_mode:         If True, adds a purple dry-run banner at the top.
    """
    date_str = date.today().strftime("%A, %B %-d, %Y")
    quote    = _daily_quote()

    # ── Index rows ────────────────────────────────────────────────────────────
    from stocks import StockData  # local import avoids circular
    from config import YIELD_TICKERS

    index_rows = ""
    for name in ["S&P 500", "Nasdaq", "Dow Jones"]:
        data       = indices.get(name) or StockData(ticker=name, error="not fetched")
        index_rows += _stock_row(name, data)

    # Treasury yield rows (separated by a subtle divider)
    treasury_names = ["5-Yr Treasury", "10-Yr Treasury"]
    treasury_rows_html = (
        '<tr><td colspan="4" style="color:#333;font-size:10px;padding:4px 8px;'
        'border-top:1px solid #2a2a2a;">— US TREASURIES —</td></tr>'
    )
    for name in treasury_names:
        data = indices.get(name) or StockData(ticker=name, error="not fetched")
        treasury_rows_html += _yield_row(name, data)

    index_rows += treasury_rows_html

    # Market context sentence
    sp = indices.get("S&P 500")
    if sp and sp.is_valid:
        direction      = "gained" if (sp.day_change_pct or 0) > 0 else "fell"
        market_context = (
            f"The S&P 500 {direction} {abs(sp.day_change_pct or 0):.2f}% "
            f"on the day, closing at ${sp.price:,.2f}."
        )
    else:
        market_context = "Market index data unavailable."

    # ── Portfolio rows ────────────────────────────────────────────────────────

    priority_rows = "".join(
        _stock_row(t, stocks.get(t) or StockData(ticker=t, error="not fetched"))
        for t in priority_tickers
    )
    portfolio_rows = "".join(
        _stock_row(t, stocks.get(t) or StockData(ticker=t, error="not fetched"))
        for t in full_portfolio
    )

    # ── Test mode banner ──────────────────────────────────────────────────────
    test_banner = ""
    if test_mode:
        test_banner = (
            '<div style="background:#7c3aed;color:#fff;padding:10px 16px;'
            'border-radius:8px;font-size:12px;font-weight:700;'
            'margin-bottom:20px;text-align:center;letter-spacing:.5px;">'
            '🧪 DRY RUN — This email was NOT sent to real recipients'
            '</div>'
        )

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
          background: #0f0f0f; color: #e8e8e8; margin: 0; padding: 0; }}
  .container {{ max-width: 680px; margin: 0 auto; padding: 24px 16px; }}
  h1 {{ font-size: 22px; color: #fff; margin-bottom: 4px; }}
  .subtitle {{ color: #888; font-size: 13px; margin-bottom: 28px; }}
  .section {{ background: #1a1a1a; border-radius: 12px; padding: 20px;
              margin-bottom: 16px; border: 1px solid #2a2a2a; }}
  .section-title {{ font-size: 15px; font-weight: 700; color: #fff;
                    margin: 0 0 14px 0; padding-bottom: 10px;
                    border-bottom: 1px solid #2a2a2a; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; color: #888; font-weight: 600; padding: 6px 8px;
        font-size: 11px; text-transform: uppercase; letter-spacing: .5px; }}
  td {{ padding: 8px; border-top: 1px solid #222; }}
  tr:first-child td {{ border-top: none; }}
  .quote {{ border-left: 3px solid #4ade80; padding: 14px 18px;
            border-radius: 0 8px 8px 0; font-style: italic;
            color: #aaa; font-size: 13px; margin-top: 16px; }}
</style>
</head>
<body>
<div class="container">

  {test_banner}

  <h1>☀️ Good Morning, Bradley</h1>
  <div class="subtitle">{date_str} &nbsp;·&nbsp; Chicago, IL</div>

  <!-- WEATHER -->
  <div class="section">
    <div class="section-title">🌤 WEATHER — Chicago 60610</div>
    {_weather_html(weather)}
  </div>

  <!-- MARKETS -->
  <div class="section">
    <div class="section-title">📈 MARKET OVERVIEW</div>
    <table>
      <tr><th>Index</th><th>Close</th><th>Day</th><th>Week</th></tr>
      {index_rows}
    </table>
    <p style="font-size:13px;color:#888;margin:10px 0 0;">{market_context}</p>
  </div>

  <!-- PORTFOLIO -->
  <div class="section">
    <div class="section-title">💼 PORTFOLIO SNAPSHOT</div>
    <table>
      <tr><th>Ticker</th><th>Price</th><th>Day %</th><th>Week %</th></tr>
      {priority_rows}
      <tr><td colspan="4" style="color:#444;font-size:10px;padding:6px 8px;
          border-top:1px solid #2a2a2a;">— — — full portfolio — — —</td></tr>
      {portfolio_rows}
    </table>
  </div>

  <!-- BUSINESS NEWS -->
  <div class="section">
    <div class="section-title">📰 BUSINESS NEWS</div>
    {_stories_html(news.get('business', []), limit=5)}
  </div>

  <!-- REAL ESTATE & MH -->
  <div class="section">
    <div class="section-title">🏠 REAL ESTATE & MANUFACTURED HOUSING</div>
    {_stories_html(news.get('real_estate', []), limit=5)}
  </div>

  <!-- TOP HEADLINES -->
  <div class="section">
    <div class="section-title">🌍 TOP HEADLINES</div>
    {_stories_html(news.get('headlines', []), limit=7)}
  </div>

  <!-- POLITICS -->
  <div class="section">
    <div class="section-title">🏛 POLITICS</div>
    {_stories_html(news.get('politics', []), limit=3)}
  </div>

  <!-- SPORTS -->
  <div class="section">
    <div class="section-title">🏆 SPORTS</div>
    {_sports_html(news)}
  </div>

  <!-- SOMETHING INTERESTING -->
  <div class="section">
    <div class="section-title">🔭 SOMETHING INTERESTING</div>
    {_stories_html(news.get('interesting', []), limit=1)}
  </div>

  <!-- QUOTE -->
  <div class="quote">{quote}</div>

</div>
</body>
</html>"""

    logger.info(f"HTML email built — {len(html):,} chars")
    return html
