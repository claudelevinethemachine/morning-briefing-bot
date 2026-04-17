"""
config.py — Load and validate the morning briefing configuration.

Config is read from (in order):
  1. BRIEFING_CONFIG env var (absolute path)
  2. ~/.claude/morning-briefing-config.json
  3. ./config.json (same directory as this file)
  4. Any mounted session folder: /sessions/*/mnt/.claude/morning-briefing-config.json

Copy config.template.json → config.json and fill in your values to get started.
"""

import glob
import json
import logging
import os
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)

# ── Default ticker lists ─────────────────────────────────────────────────────

PRIORITY_TICKERS: List[str] = [
    "VOO", "VO", "VEA", "SCHG", "SCHD", "GOOGL", "TEM", "NVDA", "UPS"
]

FULL_PORTFOLIO: List[str] = [
    "VB", "DRIV", "IEFA", "IUSV", "VONG", "IAU", "DGRO", "FNDF",
    "MU", "VIGI", "VST", "XOM", "HDV", "RIVN", "CRM", "DIS", "STE",
    "LQDA", "ELS", "UMH",
]

INDEX_SYMBOLS = {
    "^GSPC": "S&P 500",
    "^IXIC": "Nasdaq",
    "^DJI":  "Dow Jones",
    "^FVX":  "5-Yr Treasury",
    "^TNX":  "10-Yr Treasury",
}

# Tickers that represent yields (displayed as X.XX% instead of $X.XX)
YIELD_TICKERS = {"5-Yr Treasury", "10-Yr Treasury"}


# ── Config dataclass ─────────────────────────────────────────────────────────

@dataclass
class Config:
    resend_api_key: str
    from_address: str
    recipients: List[str]
    test_mode: bool = False
    priority_tickers: List[str] = field(default_factory=lambda: list(PRIORITY_TICKERS))
    full_portfolio: List[str]    = field(default_factory=lambda: list(FULL_PORTFOLIO))


# ── Internal helpers ─────────────────────────────────────────────────────────

def _find_config_file() -> Optional[str]:
    candidates = [
        os.getenv("BRIEFING_CONFIG", ""),
        os.path.expanduser("~/.claude/morning-briefing-config.json"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"),
    ]
    # Search all mounted session folders
    candidates += glob.glob("/sessions/*/mnt/.claude/morning-briefing-config.json")
    candidates += glob.glob("/sessions/*/mnt/**/morning-briefing-config.json", recursive=True)

    for path in candidates:
        if path and os.path.isfile(path):
            logger.debug(f"Config candidate found: {path}")
            return path

    return None


# ── Public API ───────────────────────────────────────────────────────────────

def load_config(test_mode: bool = False) -> Config:
    """
    Load and return a validated Config object.

    Args:
        test_mode: If True, forces test_mode=True regardless of what the file says.

    Raises:
        FileNotFoundError: Config file not found anywhere on disk.
        ValueError: Config file exists but is missing required fields or is invalid JSON.
    """
    path = _find_config_file()

    if not path:
        raise FileNotFoundError(
            "Config file not found. Expected at:\n"
            "  • ~/.claude/morning-briefing-config.json\n"
            "  • ./config.json (next to main.py)\n"
            "  • Set BRIEFING_CONFIG=/path/to/config.json\n\n"
            "Copy config.template.json to get started."
        )

    logger.info(f"Loading config from: {path}")

    try:
        with open(path) as f:
            raw = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Config file is not valid JSON: {e}")
    except OSError as e:
        raise ValueError(f"Cannot read config file: {e}")

    logger.debug(f"Config keys present: {list(raw.keys())}")

    # Validate required fields
    required = ["resend_api_key", "from_address", "recipients"]
    missing = [k for k in required if not raw.get(k)]
    if missing:
        raise ValueError(
            f"Config is missing required fields: {missing}\n"
            f"See config.template.json for the expected format."
        )

    if not isinstance(raw["recipients"], list) or not raw["recipients"]:
        raise ValueError("'recipients' must be a non-empty list of email addresses.")

    cfg = Config(
        resend_api_key=raw["resend_api_key"],
        from_address=raw["from_address"],
        recipients=raw["recipients"],
        test_mode=test_mode or bool(raw.get("test_mode", False)),
        priority_tickers=raw.get("priority_tickers", PRIORITY_TICKERS),
        full_portfolio=raw.get("full_portfolio", FULL_PORTFOLIO),
    )

    mode_label = "TEST MODE" if cfg.test_mode else "LIVE"
    logger.info(
        f"Config loaded [{mode_label}] — "
        f"recipients: {cfg.recipients} | "
        f"from: {cfg.from_address}"
    )
    return cfg
