"""First collection pass over QuestDuo, PowerPyx and Interface In Game."""

import re


def select(attrs: dict[str, list[str]]) -> list[str]:
    """Keep original linked images, preferring full gallery frames over previews."""
    quest = [
        s
        for s in attrs["src"]
        if re.fullmatch(r"https://questduo\.com/wp-content/uploads/.*-\d+x\d+\.jpg", s)
    ]
    power = [
        s
        for s in attrs["href"]
        if re.fullmatch(
            r"https://www\.powerpyx\.com/wp-content/uploads/007-first-light-collectible-.*\.jpg", s
        )
    ]
    gallery = [
        s.replace("-500x281.png", ".png")
        for s in attrs["data-src"]
        if s.startswith("https://interfaceingame.com/wp-content/uploads/007-first-light/")
        and s.endswith("-500x281.png")
        and (re.search(r"/007_\d+", s) or "gameplay" in s or "inventory" in s)
    ]
    return quest + power + gallery
