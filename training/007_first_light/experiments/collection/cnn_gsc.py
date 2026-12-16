"""Gamer Social Club article filter from the second validation collection."""

import re


def select(links: list[str]) -> list[str]:
    """Collect chapter screenshots and skip the reused article cover."""
    return [
        s
        for s in links
        if re.fullmatch(
            r"https://gamersocialclub\.ca/wp-content/uploads/2026/0[56]/[^?]*\.(?:png|webp|jpg|jpeg)",
            s,
            re.I,
        )
        and re.search(r"007|First-Light|Screenshot|Xbox", s, re.I)
        and not s.endswith("007-First-Light-Guide-scaled.webp")
    ]
