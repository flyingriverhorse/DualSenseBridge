"""Check navigation and the file boundaries of the combined GitHub Pages export."""

from pathlib import Path
import re
from urllib.parse import urlsplit

import pytest

from training.make_site import export_site


def test_gallery_portal(tmp_path: Path) -> None:
    site = tmp_path / "pages"
    export_site(site)
    assert (site / ".nojekyll").is_file()
    assert "007/index.html#chase" in (site / "index.html").read_text(encoding="utf-8")
    for folder in (site, site / "007", site / "rdr2"):
        html = (folder / "index.html").read_text(encoding="utf-8")
        base = folder if folder == site else folder / "gallery"
        if folder != site:
            assert 'href="../../index.html"' in html
        for tag, link in re.findall(r'<(\w+)\b[^>]*?\s(?:src|href)="([^"]+)"', html):
            if urlsplit(link).scheme:
                continue
            parent = folder if tag == "base" else base
            resolved = (parent / urlsplit(link).path).resolve()
            assert resolved.is_relative_to(site) and resolved.exists(), link
    for path in site.rglob("*"):
        assert "raw" not in path.relative_to(site).parts
        if path.is_file():
            assert path.name == ".nojekyll" or path.suffix in {
                ".css",
                ".js",
                ".html",
                ".json",
                ".csv",
                ".jpg",
                ".jpeg",
                ".png",
                ".webp",
                ".pgm",
            }
    with pytest.raises(FileExistsError):
        export_site(site)
