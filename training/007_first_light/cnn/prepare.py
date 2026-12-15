"""Extract a training input from a game frame or verify reviewed grids against source files."""

import argparse
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from PIL import Image

from src.detection.hud_cnn import Candidate, candidate, icon_grid

from .data import ROOT, configuration, read_grid, read_records


def extract(frame: Image.Image, region: list[float]) -> Candidate | None:
    """Apply the live component extractor and return coordinates in the original game frame."""
    x, y, w, h = region
    if not (0 <= x < x + w <= 1.000001 and 0 <= y < y + h <= 1.000001):
        raise ValueError("Invalid HUD region.")
    left, top = round(x * frame.width), round(y * frame.height)
    width, height = round(w * frame.width), round(h * frame.height)
    area = frame.crop((left, top, left + width, top + height))
    found = candidate(np.asarray(area.convert("RGB")))
    if found is None:
        return None
    return Candidate(found.mask, found.x + left, found.y + top, found.threshold)


def encode(grid: np.ndarray) -> bytes:
    """Serialize a grayscale grid as portable ASCII PGM with stable LF endings."""
    height, width = grid.shape
    rows = [" ".join(str(int(v)) for v in row) for row in grid]
    return (f"P2\n{width} {height}\n255\n" + "\n".join(rows) + "\n").encode("ascii")


def audit(directory: Path, cache: Path) -> int:
    """Verify local source checksums, coordinates, masks and PGM bytes for the whole manifest."""
    hud, _ = configuration(directory)
    records = read_records(directory)
    for record in records:
        suffix = Path(urlparse(record.url).path).suffix.lower()
        frame = cache / Path(record.name).with_suffix(suffix)
        if sha256(frame.read_bytes()).hexdigest() != record.source_sha256:
            raise ValueError(f"{record.name}: source checksum mismatch")
        with Image.open(frame) as image:
            item = extract(image, hud["region"])
        if item is None or (
            item.x,
            item.y,
            item.mask.shape[1],
            item.mask.shape[0],
            item.threshold,
        ) != (record.x, record.y, record.width, record.height, record.threshold):
            raise ValueError(f"{record.name}: component changed")
        grid = icon_grid(item.mask)
        if not np.array_equal(grid, read_grid(directory, record)):
            raise ValueError(f"{record.name}: input does not match source")
        if sha256(encode(grid)).hexdigest() != record.pgm_sha256:
            raise ValueError(f"{record.name}: encoded grid mismatch")
    return len(records)


def main() -> None:
    """Create one unlabeled grid for review, or audit an existing local screenshot cache."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, help="Original screenshot or cache folder")
    parser.add_argument("--output", type=Path, help="New .pgm path, never overwritten")
    parser.add_argument("--audit", action="store_true", help="Check all local source images")
    args = parser.parse_args()
    directory = ROOT
    if args.audit:
        if args.output:
            parser.error("--audit is read-only")
        print(
            f"Verified {audit(directory, args.source or directory / 'screenshots')} sources and inputs."
        )
        return
    if not args.source:
        parser.error("Choose a screenshot to prepare.")
    if not args.output or args.output.suffix != ".pgm":
        parser.error("Choose --output with a .pgm extension")
    hud, _ = configuration(directory)
    with Image.open(args.source) as image:
        item = extract(image, hud["region"])
    if item is None:
        parser.error("No single HUD component in this frame.")
    raw = encode(icon_grid(item.mask))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("xb") as stream:
        stream.write(raw)
    print(f"Source SHA-256 {sha256(args.source.read_bytes()).hexdigest()}")
    print(f"PGM SHA-256 {sha256(raw).hexdigest()}")
    print(
        f"x={item.x}, y={item.y}, width={item.mask.shape[1]}, height={item.mask.shape[0]}, threshold={item.threshold}"
    )


if __name__ == "__main__":
    main()
