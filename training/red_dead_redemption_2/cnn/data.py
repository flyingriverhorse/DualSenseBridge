"""Load and verify RDR2 screenshots for menu visibility training and replay."""

from collections import Counter
import csv
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
from urllib.parse import urlsplit

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
SPLITS = ("train", "validation", "test", "confirmation", "additional")
LABELS = ("open", "closed")


@dataclass(frozen=True)
class Frame:
    """One screenshot with one visibility label and its public source."""

    path: Path
    split: str
    menu: str
    page: str
    image_url: str
    original_sha256: str
    sha256: str
    trim: int

    @property
    def publisher(self) -> str:
        """Use the source page host, even if a separate CDN serves the image."""
        return urlsplit(self.page).netloc


def load() -> list[Frame]:
    """Read the combined manifest without opening or modifying any screenshots."""
    frames = []
    with (ROOT / "csv/frames.csv").open(newline="", encoding="utf-8") as file:
        for record in csv.DictReader(file):
            name = record.pop("file")
            if not re.fullmatch(r"[a-z0-9-]+\.jpg", name):
                raise ValueError(f"Invalid frame name {name}")
            if record["menu"] not in LABELS or record["split"] not in SPLITS:
                raise ValueError(f"Invalid label or split for {name}")
            trim = int(record.pop("trim"))
            frames.append(Frame(ROOT / "screenshots" / name, trim=trim, **record))
    return frames


def perceptual_hash(image: Image.Image) -> int:
    """Encode the low-frequency grayscale pattern for finding near copies."""
    gray = image.convert("L").resize((64, 36), Image.Resampling.BILINEAR)
    reduced = cv2.resize(np.asarray(gray, dtype=np.float32), (32, 32))
    values = cv2.dct(reduced)[:8, :8]
    values[0, 0] = 0
    return int.from_bytes(np.packbits(values > np.median(values)).tobytes(), "big")


def audit(frames: list[Frame]) -> dict[str, int]:
    """Reject bad hashes, repeated images and publisher leakage into the test set."""
    pages: dict[str, str] = {}
    seen: set[str] = set()
    signatures: dict[int, str] = {}
    counts: Counter[str] = Counter()
    held_out: set[str] = set()
    development: set[str] = set()
    for frame in frames:
        name = frame.path.name
        if pages.setdefault(frame.page, frame.split) != frame.split:
            raise ValueError(f"{name} has a mixed page split.")
        for url in (frame.page, frame.image_url):
            if urlsplit(url).scheme != "https" or not urlsplit(url).netloc:
                raise ValueError(f"Missing HTTPS source for {name}")
        if not re.fullmatch("[0-9a-f]{64}", frame.original_sha256):
            raise ValueError(f"Invalid source checksum for {name}")
        identifiers = {name, frame.sha256, frame.original_sha256, frame.image_url}
        if seen & identifiers:
            raise ValueError(f"Duplicate record for {name}")
        seen.update(identifiers)
        if sha256(frame.path.read_bytes()).hexdigest() != frame.sha256:
            raise ValueError(f"Image checksum mismatch for {name}")
        with Image.open(frame.path) as image:
            signature = perceptual_hash(image)
        for previous, other in signatures.items():
            if (previous ^ signature).bit_count() <= 6:
                raise ValueError(f"Near duplicate images need review: {other} and {name}")
        signatures[signature] = name
        counts[frame.split] += 1
        (held_out if frame.split in SPLITS[2:] else development).add(frame.publisher)
    if set(SPLITS) != set(counts) or held_out & development:
        raise ValueError("Each split needs data and test publishers must be independent.")
    return dict(counts)
