"""
news.py — Fetch news stories via Google News RSS feeds using feedparser.

No API key required. Each category maps to one or more RSS URLs.
Stories are deduplicated by title and returned as plain dicts.
"""

import logging
import re
from typing import Dict, List, Optional

import feedparser

logger = logging.getLogger(__name__)

FEEDPARSER_TIMEOUT = 10  # seconds (set via socket default timeout in main)

# ── Feed definitions ──────────────────────────────────────────────────────────
# Google News RSS accepts search queries via the `q=` param.
# Keep queries focused — vague queries return noise.

FEEDS: Dict[str, List[str]] = {
    "business": [
        "https://news.google.com/rss/search?q=business+financial+markets+earnings+economy&hl=en-US&gl=US&ceid=US:en",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=%5EGSPC&region=US&lang=en-US",
    ],
    "real_estate": [
        "https://news.google.com/rss/search?q=manufactured+housing+mobile+home+park+affordable+housing&hl=en-US&gl=US&ceid=US:en",
        "https://news.google.com/rss/search?q=ELS+SUI+UMH+manufactured+housing+REIT&hl=en-US&gl=US&ceid=US:en",
        "https://news.google.com/rss/search?q=mortgage+rates+housing+market+real+estate&hl=en-US&gl=US&ceid=US:en",
    ],
    "headlines": [
        "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    ],
    "politics": [
        "https://news.google.com/rss/search?q=US+politics+congress+white+house+senate&hl=en-US&gl=US&ceid=US:en",
    ],
    "bears": [
        "https://news.google.com/rss/search?q=Chicago+Bears+NFL&hl=en-US&gl=US&ceid=US:en",
    ],
    "cubs": [
        "https://news.google.com/rss/search?q=Chicago+Cubs+MLB+baseball&hl=en-US&gl=US&ceid=US:en",
    ],
    "soccer": [
        "https://news.google.com/rss/search?q=FC+Barcelona+La+Liga+Champions+League&hl=en-US&gl=US&ceid=US:en",
        "https://news.google.com/rss/search?q=Premier+League+results+standings&hl=en-US&gl=US&ceid=US:en",
    ],
    "nba_nhl": [
        "https://news.google.com/rss/search?q=NBA+NHL+scores+results+highlights&hl=en-US&gl=US&ceid=US:en",
    ],
    "interesting": [
        "https://news.google.com/rss/search?q=science+technology+discovery+space+AI+fascinating&hl=en-US&gl=US&ceid=US:en",
    ],
}

# How many stories to return per category
CATEGORY_LIMITS: Dict[str, int] = {
    "business":    5,
    "real_estate": 5,
    "headlines":   7,
    "politics":    3,
    "bears":       3,
    "cubs":        3,
    "soccer":      4,
    "nba_nhl":     3,
    "interesting": 1,
}


# ── Internal helpers ──────────────────────────────────────────────────────────

def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_title(raw: str) -> tuple[str, str]:
    """
    Google News appends the source name: 'Story title - The Guardian'.
    Returns (clean_title, source_name).
    """
    if " - " in raw:
        parts  = raw.rsplit(" - ", 1)
        return parts[0].strip(), parts[1].strip()
    return raw.strip(), ""


def _parse_feeds(urls: List[str], max_items: int) -> List[dict]:
    entries   = []
    seen      = set()
    fetch_max = max_items * 3  # gather extras to allow for dedup

    for url in urls:
        try:
            logger.debug(f"Fetching RSS: {url[:90]}…")
            feed = feedparser.parse(url)

            if feed.bozo and not feed.entries:
                exc = getattr(feed, "bozo_exception", "unknown")
                logger.warning(f"Feed parse issue ({url[:60]}): {exc}")
                continue

            logger.debug(f"  → {len(feed.entries)} entries")

            for entry in feed.entries:
                raw_title = entry.get("title", "").strip()
                if not raw_title or raw_title in seen:
                    continue
                seen.add(raw_title)

                title, source = _clean_title(raw_title)
                summary       = _strip_html(entry.get("summary", ""))
                if len(summary) > 280:
                    summary = summary[:277] + "…"

                entries.append({
                    "title":     title,
                    "source":    source,
                    "summary":   summary,
                    "link":      entry.get("link", ""),
                    "published": entry.get("published", ""),
                })

                if len(entries) >= fetch_max:
                    break

        except Exception as e:
            logger.error(f"Error parsing feed {url[:60]}: {type(e).__name__}: {e}")

    return entries[:max_items]


# ── Public API ────────────────────────────────────────────────────────────────

def fetch_all_news() -> Dict[str, List[dict]]:
    """
    Fetch all news categories. Returns a dict keyed by category name.
    Each value is a list of story dicts with keys:
        title, source, summary, link, published
    """
    import socket
    socket.setdefaulttimeout(FEEDPARSER_TIMEOUT)

    logger.info("Fetching news feeds…")
    results: Dict[str, List[dict]] = {}

    for category, urls in FEEDS.items():
        limit          = CATEGORY_LIMITS.get(category, 5)
        stories        = _parse_feeds(urls, max_items=limit)
        results[category] = stories
        logger.info(f"  {category:15s} → {len(stories)} stories")

    total = sum(len(v) for v in results.values())
    logger.info(f"News fetch complete — {total} total stories across {len(results)} categories")
    return results
