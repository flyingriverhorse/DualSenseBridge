"""Convert one tightly cropped bright HUD icon to a small, reviewable training grid."""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from training.cli_paths import workspace_path


def prepare(source: Path, destination: Path) -> float:
    """Write an ASCII PGM coverage grid and return the input's width-to-height ratio."""
    if destination.suffix != ".pgm":
        raise ValueError("Choose a .pgm output file.")
    with Image.open(source) as image:
        aspect = image.width / image.height
        mask = (np.asarray(image.convert("RGB")).min(axis=2) >= 190).astype(np.float32)
    if mask.min() == mask.max():
        raise ValueError("The crop must contain both foreground and background.")
    grid = np.rint(cv2.resize(mask, (6, 4), interpolation=cv2.INTER_AREA) * 9).astype(int)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with destination.open("x", encoding="ascii", newline="\n") as stream:
        stream.write("P2\n6 4\n9\n")
        np.savetxt(stream, grid, fmt="%d")
    return aspect


def main() -> None:
    """Print a candidate manifest row for manual labeling after conversion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("icon")
    parser.add_argument("output")
    args = parser.parse_args()
    source = workspace_path(parser, args.icon)
    destination = workspace_path(parser, args.output)
    aspect = prepare(source, destination)
    print(f"{destination.name},{aspect:.4f},<preset>,<train or check>")


if __name__ == "__main__":
    main()
