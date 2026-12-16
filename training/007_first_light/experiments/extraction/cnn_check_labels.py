"""Inspect uncertain labels in context without asking the model for labels."""

import argparse
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

from ..collection.cnn_collect import inventory, source
from .cnn_scan import save

EXAMPLES = (
    "gsc04-006",
    "gsc04-007",
    "gsc04-017",
    "gsc04-018",
    "gsc04-025",
    "gsc04-029",
    "gsc04-031",
    "gsc09-012",
    "gsc09-004",
    "gsc01-002",
    "gsc07-014",
    "gsc04-002",
)


def overview(ids: list[str], path: Path) -> None:
    """Show the whole HUD around each proposed shape for manual review."""
    originals = {source(r).stem: source(r) for r in inventory()}
    canvas = np.zeros((((len(ids) + 3) // 4) * 180, 1280, 3), np.uint8)
    for i, key in enumerate(ids):
        with Image.open(originals[key]) as image:
            w, h = image.size
            area = image.crop((int(w * 0.73), int(h * 0.75), w, h))
            crop = cv.resize(
                np.asarray(area.convert("RGB"))[:, :, ::-1], (320, 158), interpolation=cv.INTER_AREA
            )
        y, x = (i // 4) * 180, (i % 4) * 320
        canvas[y : y + 158, x : x + 320] = crop
        cv.putText(
            canvas,
            key,
            (x + 4, y + 174),
            cv.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv.LINE_AA,
        )
    save(path, canvas)


def main() -> None:
    """Accept inventory IDs or regenerate the last hand-reviewed contact sheet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    overview(args.ids or list(EXAMPLES), args.output)


if __name__ == "__main__":
    main()
