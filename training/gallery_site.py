"""Adapt local gallery navigation for a standalone site or the shared Pages portal."""

from pathlib import Path


def gallery_html(gallery: Path, *, portal: bool) -> str:
    # Keep the assets relative to gallery/ even under a GitHub project subpath.
    html = (gallery / "index.html").read_text(encoding="utf-8")
    html = html.replace("<head>", '<head>\n  <base href="./gallery/">', 1)
    return html.replace(
        'href="../../../index.html"', 'href="../../index.html"' if portal else "hidden"
    )
