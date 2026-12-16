"""Resolve the original Into Indie Games image behind its WordPress resize URL."""

from urllib.parse import urlparse


def originals(links: list[str]) -> list[str]:
    """Use only the original image host and discard image proxy transform parameters."""
    result = []
    prefix = "https://i0.wp.com/intoindiegames.com/wp-content/uploads/"
    for url in links:
        if (
            url.startswith(prefix)
            and "resize" in url
            and any(pattern in url for pattern in ("Screenshot-2026-0", "007", "First-Light"))
        ):
            result.append("https:/" + urlparse(url).path)
    return result
