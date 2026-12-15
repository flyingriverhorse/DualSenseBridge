"""Build grayscale montages of HUD regions that the original extractor missed."""

import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from .cnn_scan import initial_frames, sheet


def summary(path: Path) -> np.ndarray:
    """Recreate the original 224 × 104 visual review crop, including JPEG subsampling."""
    from PIL import Image

    with Image.open(path) as image:
        reduced = image.width > 1900 and image.format == "JPEG"
    pixels = cv.imread(str(path), cv.IMREAD_REDUCED_COLOR_2 if reduced else cv.IMREAD_COLOR)
    if pixels is None:
        raise FileNotFoundError(path)
    h, w = pixels.shape[:2]
    region = pixels[round(0.76 * h) : round(0.99 * h), round(0.70 * w) : round(0.98 * w)]
    thumbnail = cv.resize(region.min(axis=2), (224, 104), interpolation=cv.INTER_AREA)
    return thumbnail[21:96, 76:223]


def main() -> None:
    """Recreate the missed-frame pages with at most 128 tiles per sheet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    hits = []
    misses = []
    for path, hit in initial_frames():
        (hits if hit else misses).append((path.stem, summary(path)))
    for group in ("pp", "qd", "rk", "extraig", "rg", "iface", "ah"):
        subset = [item for item in misses if item[0].startswith(group)]
        for start in range(0, len(subset), 128):
            sheet(
                subset[start : start + 128],
                args.output / f"miss-{group}{start // 128}.png",
                overview=True,
            )
    sheet(hits, args.output / "hit-check.png", overview=True)
    print(f"Reviewed {len(hits)} hits and {len(misses)} misses.")


if __name__ == "__main__":
    main()
