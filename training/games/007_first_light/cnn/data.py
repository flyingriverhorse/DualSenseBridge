"""Load reviewed images and enforce dataset boundaries shared by training and evaluation."""

import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlparse

import numpy as np
from PIL import Image

from src.detection.hud_cnn import HEIGHT, WIDTH

ROOT = Path(__file__).resolve().parent
SPLITS = ("train", "validation", "test")
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Record:
    """A single reviewed component with a reference to its capture source."""

    name: str
    label: str
    split: str
    group: str
    page: str
    url: str
    source_sha256: str
    pgm_sha256: str
    x: int
    y: int
    width: int
    height: int
    threshold: int

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Record":
        """Parse a manifest row without accepting absolute or parent paths."""
        name = row["name"]
        if not re.fullmatch(r"[a-z0-9_-]+\.pgm", name):
            raise ValueError(f"{name}: expected a local PGM filename")
        for key in ("url", "page"):
            url = urlparse(row[key])
            if url.scheme != "https" or not url.hostname:
                raise ValueError(f"{name}: invalid {key}")
        for key in ("source_sha256", "pgm_sha256"):
            if not re.fullmatch("[0-9a-f]{64}", row[key]):
                raise ValueError(f"{name}: invalid {key}")
        return cls(
            name,
            row["label"],
            row["split"],
            row["group"],
            row["page"],
            row["url"],
            row["source_sha256"],
            row["pgm_sha256"],
            int(row["x"]),
            int(row["y"]),
            int(row["width"]),
            int(row["height"]),
            int(row["threshold"]),
        )


def configuration(directory: Path) -> tuple[dict, list[str]]:
    """Read the fixed HUD region and output order for this dataset."""
    hud = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    labels = [item["preset"] for item in hud["classes"]] + [UNKNOWN]
    if len(labels) < 3 or len(set(labels)) != len(labels):
        raise ValueError("Use at least two distinct presets and reserve unknown.")
    return hud, labels


def read_records(directory: Path) -> list[Record]:
    """Reject duplicate source frames, repeated model inputs and capture groups that leak across splits."""
    _, labels = configuration(directory)
    with (directory / "csv" / "samples.csv").open(encoding="utf-8", newline="") as stream:
        rows = [Record.from_row(row) for row in csv.DictReader(stream)]
    by_group: dict[str, str] = {}
    seen: set[str] = set()
    for r in rows:
        if r.label not in labels or r.split not in SPLITS or not r.group:
            raise ValueError(f"{r.name}: invalid class, split or group")
        if min(r.x, r.y) < 0 or min(r.height, r.width) < 1 or not 0 < r.threshold < 256:
            raise ValueError(f"{r.name}: invalid component geometry")
        keys = {r.name, r.source_sha256, r.pgm_sha256, r.url}
        if seen.intersection(keys):
            raise ValueError(f"{r.name}: duplicate frame or grid")
        seen.update(keys)
        for key in (r.group, r.page):
            if by_group.setdefault(key, r.split) != r.split:
                raise ValueError(f"{r.name}: group crosses splits")
    if set(r.label for r in rows if r.split == "train") != set(labels):
        raise ValueError("Missing training class")
    if set(r.split for r in rows) != set(SPLITS):
        raise ValueError("Missing train, validation or test split")
    return rows


def read_grid(directory: Path, record: Record) -> np.ndarray:
    """Verify the exact PGM bytes and return a 2D grayscale input."""
    folder = (directory / "images").resolve()
    path = (folder / record.name).resolve()
    if path.parent != folder or sha256(path.read_bytes()).hexdigest() != record.pgm_sha256:
        raise ValueError(f"{record.name}: PGM checksum or path mismatch")
    with Image.open(path) as image:
        if image.mode != "L" or image.format != "PPM" or image.size != (WIDTH, HEIGHT):
            raise ValueError(f"{record.name}: incorrect image size or mode")
        return np.array(image, dtype=np.uint8)
