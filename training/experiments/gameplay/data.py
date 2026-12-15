"""Audit and rebuild game-specific screenshot sets without starting a game."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from urllib.parse import urlsplit

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAMES = ("metro_exodus", "red_dead_redemption_2")
WHEEL_GAME = "red_dead_redemption_2"
SPLITS = ("train", "validation", "test")


@dataclass(frozen=True)
class Frame:
    """One screenshot with three independent observations and its public source."""

    path: Path
    split: str
    equipment: str
    hud: str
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


def load(game: str, *, confirmation: bool = False) -> list[Frame]:
    """Read only flat image names, with one row per reviewed screenshot."""
    if game not in GAMES:
        raise ValueError(f"Unknown experiment {game}")
    manifest = "confirmation.csv" if confirmation else "frames.csv"
    return _table(ROOT / game, manifest)


def wheel_frames() -> list[Frame]:
    """Keep the later RDR2 study out of every earlier training and replay command."""
    return _table(ROOT / WHEEL_GAME, "wheels.csv")


def wheel_tabs(frames: list[Frame]) -> dict[str, str]:
    """Read the reviewed active heading for analysis only. The CNN sees open or closed."""
    expected = {f.path.name for f in frames if f.menu == "open"}
    values = {}
    with (ROOT / WHEEL_GAME / "csv/wheel_tabs.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            name, tab = row["file"], row["tab"]
            if name in values or name not in expected:
                raise ValueError(f"Unexpected or repeated wheel entry for {name}")
            if tab not in ("weapons", "fishing", "items", "horse", "unreadable"):
                raise ValueError(f"Invalid menu heading for {name}")
            if tab != "unreadable" and not row["active_heading"].strip():
                raise ValueError(f"Missing visible heading for {name}")
            values[name] = tab
    if set(values) != expected:
        raise ValueError("Some open wheels are missing their reviewed headings.")
    return values


def _table(base: Path, manifest: str) -> list[Frame]:
    """Resolve reviewed frame names only within the dataset's image folder."""
    frames = []
    with (base / "csv" / manifest).open(newline="", encoding="utf-8") as file:
        for record in csv.DictReader(file):
            if (record["split"] == "confirmation") != (manifest == "confirmation.csv"):
                raise ValueError(f"Incorrect split in {manifest}")
            name = record.pop("file")
            if not re.fullmatch(r"[a-z0-9-]+\.jpg", name):
                raise ValueError(f"Invalid frame name {name}")
            trim = int(record.pop("trim"))
            frames.append(Frame(base / "images" / name, trim=trim, **record))
    return frames


def prepare(raw: bytes, trim: int) -> bytes:
    """Remove declared horizontal bars, then save a proportional JPEG up to 768 px wide."""
    with Image.open(BytesIO(raw)) as original:
        width, height = original.size
        if not 0 <= trim < height // 2:
            raise ValueError("Invalid top and bottom trim.")
        image = original.crop((0, trim, width, height - trim)).convert("RGB")
    if image.width > 768:
        image = image.resize(
            (768, round(768 * image.height / image.width)), Image.Resampling.LANCZOS
        )
    output = BytesIO()
    image.save(output, format="JPEG", quality=88, optimize=True)
    return output.getvalue()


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
        if (
            frame.split not in (*SPLITS, "confirmation")
            or pages.setdefault(frame.page, frame.split) != frame.split
        ):
            raise ValueError(f"{name} has a missing or mixed page split.")
        if (
            frame.equipment not in ("map", "unknown")
            or frame.hud not in ("unknown", "bag", "book")
            or frame.menu not in ("open", "closed")
        ):
            raise ValueError(f"Invalid observations in {name}")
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
        (held_out if frame.split in ("test", "confirmation") else development).add(frame.publisher)
    if not set(SPLITS).issubset(counts) or held_out & development:
        raise ValueError("Each split needs data and test publishers must be independent.")
    return dict(counts)


def rebuild(frames: list[Frame], originals: Path, destination: Path) -> None:
    """Recreate normalized images from checksummed local downloads in a fresh directory."""
    destination.mkdir(parents=True, exist_ok=False)
    for frame in frames:
        raw = (originals / (frame.path.stem + ".bin")).read_bytes()
        if sha256(raw).hexdigest() != frame.original_sha256:
            raise ValueError(f"Source changed for {frame.path.name}")
        jpeg = prepare(raw, frame.trim)
        if sha256(jpeg).hexdigest() != frame.sha256:
            raise ValueError(
                f"JPEG output changed for {frame.path.name}. Check the Pillow version."
            )
        (destination / frame.path.name).write_bytes(jpeg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--originals", type=Path, help="Local directory of source files named <id>.bin"
    )
    parser.add_argument("--output", type=Path, help="New directory for re-encoded copies")
    args = parser.parse_args()
    if bool(args.originals) != bool(args.output):
        parser.error("Use --originals and --output together.")
    for game in GAMES:
        rows = load(game) + load(game, confirmation=True)
        if game == WHEEL_GAME:
            rows.extend(wheel_frames())
            print("Active wheel headings", dict(Counter(wheel_tabs(rows).values())))
        print(game, audit(rows))
        if args.originals:
            rebuild(rows, args.originals, args.output / game)
