"""Recreate the fixed-brightness scan and its review sheets from the original frame list."""

import argparse
import csv
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

from ..collection.cnn_collect import inventory, source

HERE = Path(__file__).resolve().parent


def scan(rgb: np.ndarray) -> np.ndarray | None:
    """Freeze first-pass geometry and the single 190 threshold for comparison with v2."""
    height, width = rgb.shape[:2]
    _, labels, stats, _ = cv.connectedComponentsWithStats((rgb.min(axis=2) >= 190).astype("uint8"))
    masks = []
    for i, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if (
            0.08 * width <= w <= 0.51 * width
            and 0.11 * height < h < 0.37 * height
            and 1.07 < w / h < 5
            and 0.13 < area / (w * h) < 0.71
            and 0.46 * width < x + w < 0.96 * width
            and 0 < y < y + h < height
        ):
            masks.append((labels[y : y + h, x : x + w] == i).astype(np.uint8) * 255)
    return masks[0] if len(masks) == 1 else None


def region(image: Image.Image) -> np.ndarray:
    """Return the lower-right game HUD at original resolution."""
    x, y = round(0.70 * image.width), round(0.76 * image.height)
    w, h = round(0.28 * image.width), round(0.23 * image.height)
    return np.asarray(image.crop((x, y, x + w, y + h)).convert("RGB"))


def initial_frames() -> list[tuple[Path, bool]]:
    """Locate first-pass captures, including four removed before the second pass."""
    paths = {row["file"]: source(row) for row in inventory()}
    with (HERE / "csv" / "scan_v1.csv").open(encoding="utf-8", newline="") as stream:
        return [
            (paths.get(row["file"], HERE / "v1" / "other" / row["file"]), row["extracted"] == "1")
            for row in csv.DictReader(stream)
        ]


def save(path: Path, pixels: np.ndarray) -> None:
    """Store a review sheet in the requested output directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv.imwrite(str(path), pixels):
        raise OSError(f"Cannot save {path.name}")


def sheet(rows: list[tuple[str, np.ndarray]], path: Path, *, overview: bool = False) -> None:
    """Render a labeled eight-column sheet of unnormalized masks for human inspection."""
    if not rows:
        return
    line = 76 if overview else 64
    pixels = np.full((line * ((len(rows) + 7) // 8), 1280), 4 if overview else 18, np.uint8)
    for i, (key, mask) in enumerate(rows):
        h, w = mask.shape
        scale = min(146 / w, 40 / h)
        size = (138, 56) if overview else (round(w * scale), round(h * scale))
        thumb = cv.resize(mask, size, interpolation=cv.INTER_AREA)
        y, x = (i // 8) * line, (i % 8) * 160
        dy, dx = (1, 1) if overview else (2, 4)
        pixels[y + dy : y + dy + thumb.shape[0], x + dx : x + dx + thumb.shape[1]] = thumb
        cv.putText(
            pixels,
            key,
            (x + 2, y + (71 if overview else 57)),
            cv.FONT_HERSHEY_SIMPLEX,
            0.407 if overview else 0.45,
            217 if overview else 210,
            1,
            cv.LINE_AA,
        )
        pixels[y + line - 1] = 100 if overview else 90
        pixels[:, x + 159] = 100 if overview else 90
    save(path, pixels)


def main() -> None:
    """Replay the historic selection on all 1,480 originals using the optional raw cache."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    matches = []
    for path, expected in initial_frames():
        # v1 decoded the full frame with OpenCV. Later experiments used Pillow.
        frame = cv.imread(str(path))
        if frame is None:
            raise FileNotFoundError(path)
        mask = scan(region(Image.fromarray(frame[:, :, ::-1])))
        if (mask is not None) != expected:
            raise ValueError(f"{path.name} differs from the original v1 pass")
        if mask is not None:
            matches.append((path.stem, mask))
    sheet(matches, args.output / "cnn-candidates.png")
    for group in sorted({key.split("-")[0] for key, _ in matches}):
        rows = [row for row in matches if row[0].startswith(group + "-")]
        sheet(rows, args.output / f"sheet-{group}.png")
    print(f"v1 recovered {len(matches)} candidates.")


if __name__ == "__main__":
    main()
