"""Image selection rules for All Things How and Raider King challenge guides."""

import re


def select(links: list[str]) -> list[str]:
    """Retain the original All Things How frames and the 1024-pixel Raider King variants."""
    return [
        s
        for s in links
        if (
            s.startswith("https://static.allthings.how/content/images/2026/0")
            and s.endswith((".png", ".jpg", ".webp"))
        )
        or (
            s.startswith("https://raiderking.com/wp-content/uploads/")
            and "007" in s
            and re.search(r"-1024x\d+", s)
        )
    ]
