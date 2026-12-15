"""Local data adapter for the training guide. No URLs or network access are required."""

import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

import numpy as np
from PIL import Image

from src.detection.hud_cnn import HEIGHT, WIDTH

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
SPLITS = ("train", "validation", "test")
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Record:
    """One local screenshot and the verified grid used for training or evaluation."""

    name: str
    label: str
    session: str
    split: str
    file: str
    source_sha256: str
    pgm_sha256: str
    x: int
    y: int
    width: int
    height: int
    threshold: int

    @property
    def url(self) -> str:
        """The shared source audit only needs the original file extension."""
        return self.file


def configuration(directory: Path, project: Path = PROJECT) -> tuple[dict, list[str]]:
    """Check game settings and match the ordered output IDs to real app presets."""
    cfg = json.loads((directory / "config.json").read_text(encoding="utf-8-sig"))
    presets = json.loads((project / "presets.json").read_text(encoding="utf-8"))
    if cfg["game"] != project.name or not re.fullmatch(r"[a-z0-9][a-z0-9_]*", cfg["game"]):
        raise ValueError("The game ID must match the project folder.")
    if not isinstance(cfg.get("radial_menu", False), bool):
        raise ValueError("Use true or false for radial_menu.")
    exe = cfg["exe"]
    if (
        not isinstance(exe, str)
        or not re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]+\.exe', exe, re.IGNORECASE)
        or exe != exe.strip()
        or exe.startswith(".")
        or PureWindowsPath(exe).is_reserved()
    ):
        raise ValueError("Use the game process name ending in .exe, without a path.")
    x, y, w, h = cfg["region"]
    if (
        any(type(value) not in (int, float) for value in (x, y, w, h))
        or not (0 <= x < x + w <= 1.000001 and 0 <= y < y + h <= 1.000001)
        or min(round(w * 10000), round(h * 10000)) < 8
    ):
        raise ValueError("Use a visible region [left, top, width, height] inside the game window.")
    labels = [item["preset"] for item in cfg["classes"]]
    if len(labels) < 2 or len(set(labels)) != len(labels) or UNKNOWN in labels:
        raise ValueError(
            "Choose at least two distinct preset IDs. The last output is always unknown."
        )
    if any(
        not isinstance(item.get("name"), str) or not item["name"].strip() for item in cfg["classes"]
    ):
        raise ValueError("Give each class a display name.")
    missing = [key for key in [cfg["preset"], *labels] if key not in presets]
    if missing:
        raise ValueError(f"Unknown preset IDs: {missing}. Check presets.json.")
    return cfg, [*labels, UNKNOWN]


def table(path: Path, fields: list[str]) -> list[dict[str, str]]:
    """Read an unambiguous CSV, allowing a UTF-8 byte order mark from spreadsheets."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != fields:
            raise ValueError(f"Expected CSV header in {path.name}: {','.join(fields)}")
        rows = list(reader)
    if not rows or any(None in row or not all(row.values()) for row in rows):
        raise ValueError(f"Add complete rows to {path.name}.")
    return rows


def selection(project: Path = PROJECT) -> dict[str, tuple[str, str, str]]:
    """Join filenames to human labels and session splits. Reject overlapping sessions."""
    _, labels = configuration(project / "cnn", project)
    roles = {}
    for entry in table(project / "splits.csv", ["session", "split"]):
        session, split = entry["session"], entry["split"]
        if session in roles or split not in SPLITS or not session.strip():
            raise ValueError(f"Give session {session!r} one split from {SPLITS}.")
        roles[session] = split
    result = {}
    stems = set()
    for entry in table(project / "labels.csv", ["file", "session", "label"]):
        name, session, label = entry["file"], entry["session"], entry["label"]
        if not re.fullmatch(r"[a-z0-9_-]+\.(png|jpg|jpeg|webp)", name):
            raise ValueError(f"Use a plain lowercase image filename in screenshots/: {name}")
        stem = Path(name).stem
        if stem in stems:
            raise ValueError(f"Duplicate image ID: {stem}")
        if session not in roles or label not in labels:
            raise ValueError(f"{name}: check session {session!r} and label {label!r}.")
        stems.add(stem)
        result[name] = (session, roles[session], label)
    if {split for _, split, _ in result.values()} != set(SPLITS):
        raise ValueError("Include labeled frames in train, validation and test.")
    if {label for _, split, label in result.values() if split == "train"} != set(labels):
        raise ValueError("Include every preset and unknown in training.")
    return result


def read_records(directory: Path) -> list[Record]:
    """Check that the prepared data still matches the input settings and assignments."""
    if (directory / "csv/config.sha256").read_text().strip() != sha256(
        (directory / "config.json").read_bytes()
    ).hexdigest():
        raise ValueError("Settings changed after preparation. Rebuild the dataset.")
    selected = selection()
    records = []
    seen = set()
    for row in table(directory / "csv/samples.csv", list(Record.__dataclass_fields__)):
        name, file = row["name"], row["file"]
        if selected.get(file) != (row["session"], row["split"], row["label"]):
            raise ValueError(f"{file}: labels or splits changed. Rebuild the dataset.")
        if name != Path(file).stem + ".pgm":
            raise ValueError(f"Unexpected PGM filename: {name}")
        keys = {name, row["pgm_sha256"], row["source_sha256"]}
        if seen.intersection(keys):
            raise ValueError(f"{file}: duplicate filename, original or grid.")
        seen.update(keys)
        records.append(
            Record(
                name,
                row["label"],
                row["session"],
                row["split"],
                file,
                row["source_sha256"],
                row["pgm_sha256"],
                int(row["x"]),
                int(row["y"]),
                int(row["width"]),
                int(row["height"]),
                int(row["threshold"]),
            )
        )
    if len(records) != len(selected):
        raise ValueError("The selection changed. Rebuild the dataset.")
    return records


def read_grid(directory: Path, record: Record) -> np.ndarray:
    """Validate the exact PGM bytes and return a channel of grayscale pixels."""
    folder = (directory / "images").resolve()
    path = (folder / record.name).resolve()
    if path.parent != folder or sha256(path.read_bytes()).hexdigest() != record.pgm_sha256:
        raise ValueError(f"{record.name}: PGM path or checksum differs.")
    with Image.open(path) as image:
        if image.mode != "L" or image.format != "PPM" or image.size != (WIDTH, HEIGHT):
            raise ValueError(f"{record.name}: expected a {WIDTH} by {HEIGHT} grayscale PGM.")
        return np.array(image, dtype=np.uint8)
