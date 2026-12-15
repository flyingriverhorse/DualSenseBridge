"""Inspect image attributes in locally saved public guide pages without making requests."""

from html.parser import HTMLParser
from pathlib import Path


class Images(HTMLParser):
    """Keep ordered, absolute image links from the attributes used by the source sites."""

    def __init__(self) -> None:
        """Collect links in source order without performing network requests."""
        super().__init__()
        self.urls: dict[str, list[str]] = {"src": [], "href": [], "data-src": []}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Ignore tracking attributes, alternate text and unrelated HTML."""
        for key, value in attrs:
            if key not in self.urls or not value or not value.startswith("https://"):
                continue
            if (
                (tag == "img" and key == "src")
                or (tag == "a" and key == "href")
                or key == "data-src"
            ):
                self.urls[key].append(value)


def attributes(path: Path) -> dict[str, list[str]]:
    """Read page markup locally, preserving document order and decoding HTML entities."""
    parser = Images()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser.urls
