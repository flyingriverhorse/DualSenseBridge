"""Inspect one cached guide with the selectors from all collection passes."""

import argparse
from pathlib import Path

from training.cli_paths import workspace_path

from . import cnn_ah, cnn_alternates, cnn_extras, cnn_gsc, cnn_more_frames
from .cnn_more import attributes


def discover(path: Path) -> list[str]:
    """Return candidate links once each without downloading them or assigning labels."""
    attrs = attributes(path)
    sources = attrs["src"]
    links = cnn_more_frames.select(attrs)
    links.extend(cnn_ah.select(sources))
    links.extend(cnn_gsc.select(sources))
    links.extend(cnn_extras.select(sources + attrs["data-src"]))
    links.extend(cnn_alternates.originals(sources))
    return list(dict.fromkeys(links))


def main() -> None:
    """List links for human review from a saved public guide."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html")
    args = parser.parse_args()
    for link in discover(workspace_path(parser, args.html)):
        print(link)


if __name__ == "__main__":
    main()
