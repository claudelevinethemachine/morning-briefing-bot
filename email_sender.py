"""
email_sender.py — Send the morning briefing via the Resend API.

In TEST MODE (dry_run=True):
  - The email is NOT sent.
  - An HTML preview is saved to /tmp/morning-briefing-preview.html.
  - All the "would have sent" details are logged clearly.
"""

import logging
import os
from datetime import date
from pathlib import Path
from typing import List

import requests

logger = logging.getLogger(__name__)

RESEND_API_URL   = "https://api.resend.com/emails"
PREVIEW_FILENAME = "morning-briefing-preview.html"
REQUEST_TIMEOUT  = 20  # seconds


def _build_subject() -> str:
    today = date.today().strftime("%A, %B %-d, %Y")
    return f"☀️ Morning Briefing — {today}"


def _save_preview(html: str) -> str:
    """Save HTML to /tmp for inspection. Returns the saved path."""
    path = Path("/tmp") / PREVIEW_FILENAME
    try:
        path.write_text(html, encoding="utf-8")
        logger.info(f"Preview saved → {path}")
    except OSError as e:
        logger.warning(f"Could not save preview to {path}: {e}")
    return str(path)


def send_email(
    html: str,
    recipients: List[str],
    from_address: str,
    api_key: str,
    test_mode: bool = False,
) -> bool:
    """
    Send the HTML email to every recipient via Resend.

    Args:
        html:          The complete HTML email body.
        recipients:    List of 'To' email addresses.
        from_address:  Verified Resend sender address (e.g. 'briefing@yourdomain.com').
        api_key:       Resend API key (re_xxxx…).
        test_mode:     If True, skip sending and log a dry-run summary instead.

    Returns:
        True if all sends succeeded (or if test_mode), False if any send failed.
    """
    subject      = _build_subject()
    preview_path = _save_preview(html)

    logger.info(f"Subject    : {subject}")
    logger.info(f"Recipients : {recipients}")
    logger.info(f"From       : {from_address}")
    logger.info(f"HTML size  : {len(html):,} chars")

    # ── DRY RUN path ─────────────────────────────────────────────────────────
    if test_mode:
        logger.info("━" * 60)
        logger.info("  🧪  DRY RUN — email NOT sent")
        logger.info(f"  Would have sent to : {', '.join(recipients)}")
        logger.info(f"  Subject            : {subject}")
        logger.info(f"  Preview saved to   : {preview_path}")
        logger.info("━" * 60)
        return True

    # ── LIVE send path ────────────────────────────────────────────────────────
    logger.info(f"Sending via Resend API ({RESEND_API_URL})…")

    # Basic key sanity check
    if not api_key or api_key.startswith("re_XXXX"):
        logger.error(
            "Resend API key looks like a placeholder. "
            "Update 'resend_api_key' in your config file."
        )
        return False

    all_ok = True

    for recipient in recipients:
        logger.info(f"  → Sending to {recipient}…")
        try:
            resp = requests.post(
                RESEND_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type":  "application/json",
                },
                json={
                    "from":    from_address,
                    "to":      [recipient],
                    "subject": subject,
                    "html":    html,
                },
                timeout=REQUEST_TIMEOUT,
            )

            logger.debug(f"  Resend response: HTTP {resp.status_code}  body: {resp.text[:200]}")

            if resp.status_code in (200, 201):
                logger.info(f"  ✅ Sent to {recipient} (HTTP {resp.status_code})")
            else:
                logger.error(
                    f"  ❌ Failed to send to {recipient}: "
                    f"HTTP {resp.status_code} — {resp.text}"
                )
                all_ok = False

        except requests.Timeout:
            logger.error(f"  ❌ Request timed out sending to {recipient}")
            all_ok = False
        except requests.RequestException as e:
            logger.error(f"  ❌ Network error sending to {recipient}: {type(e).__name__}: {e}")
            all_ok = False

    return all_ok
