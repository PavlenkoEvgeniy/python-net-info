"""Open HTTPS links in the user's default browser."""

from __future__ import annotations

import logging
import webbrowser

logger = logging.getLogger(__name__)


def open_url(url: str) -> bool:
    """Open an HTTPS URL; reject any other scheme."""
    if not isinstance(url, str) or not url.startswith("https://"):
        logger.warning("Refusing to open a non-HTTPS URL: %s", url)
        return False
    if not webbrowser.open(url):
        logger.warning("Could not open the URL in a browser: %s", url)
        return False
    return True
