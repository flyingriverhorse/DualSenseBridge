"""The Review Geek walkthrough screenshot selector."""

import re


def select(links: list[str]) -> list[str]:
    """Return original May and June image links in source order."""
    return [
        s
        for s in links
        if re.fullmatch(
            r"https://www\.thereviewgeek\.com/wp-content/uploads/2026/0[56]/.*\.(?:jpg|jpeg|png|webp)",
            s,
        )
    ]
