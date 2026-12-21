"""Export the gallery home page and verified viewers without private training files."""

import argparse
from importlib import import_module
from pathlib import Path

import cv2

from training.cli_paths import workspace_path
from training.red_dead_redemption_2 import make_gallery as rdr2
from training.resident_evil_requiem import make_gallery as requiem

ROOT = Path(__file__).resolve().parents[1]
bond = import_module("training.007_first_light.make_gallery")


def export_site(destination: Path) -> None:
    """Keep local links in the checkout and short paths in the published project."""
    destination.mkdir(parents=True)
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    for folder, slug, screenshots, gallery in (
        ("007_first_light", "007", "hud/screenshots/", bond),
        ("red_dead_redemption_2", "rdr2", "screenshots/", rdr2),
        ("resident_evil_requiem", "re9", "screenshots/", requiem),
    ):
        gallery.export_site(destination / slug, portal=True)
        source = f"training/{folder}/"
        home = home.replace(source + "gallery/index.html", f"{slug}/index.html")
        home = home.replace(source + screenshots, f"{slug}/screenshots/")
    (destination / "index.html").write_text(home, encoding="utf-8", newline="\n")
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    export_site(workspace_path(parser, args.destination))
