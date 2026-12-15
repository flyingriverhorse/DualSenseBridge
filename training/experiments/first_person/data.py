"""Read local session labels and crop RGB inputs with the live detector's transforms."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from guide.starter.data import SPLITS, configuration, selection
from src.detection.dynamic import bounds
from src.detection.scene_cnn import prepare_rgb
from src.games.vision import Equipment


@dataclass(frozen=True)
class Sample:
    """One prepared RGB input with the source and input hashes used by the run."""

    path: Path
    session: str
    split: str
    label: str
    source_hash: str
    input_hash: str
    pixels: np.ndarray

    def crop(self, region: tuple) -> Image.Image:
        """Reopen the original for OpenCV evaluation and detect edits since preparation."""
        if sha256(self.path.read_bytes()).hexdigest() != self.source_hash:
            raise ValueError(f"{self.path.name} changed during training.")
        return read_crop(self.path, region)


@dataclass(frozen=True)
class Dataset:
    """Ordered output labels include a final unknown class, absent from the profile."""

    config: dict
    equipment: Equipment
    labels: list[str]
    examples: list[Sample]

    def rows(self, split: str) -> list[Sample]:
        return [row for row in self.examples if row.split == split]


def read_crop(path: Path, region: tuple) -> Image.Image:
    """Extract the same game rectangle at each source resolution."""
    with Image.open(path) as image:
        x, y, w, h = bounds((0, 0, *image.size), region)
        return image.crop((x, y, x + w, y + h)).convert("RGB")


def load(project: Path) -> Dataset:
    """Require independent sessions and reject duplicate originals and model inputs."""
    project = project.resolve()
    config, labels = configuration(project / "cnn", project)
    if config.get("mode") != "first_person":
        raise ValueError("Create an RGB project using new_project.py --first-person.")
    equipment = Equipment().override(
        {
            "enabled": True,
            "model": "equipment.onnx",
            "classes": config["classes"],
            "region": config["region"],
            "input_size": config["input_size"],
            "confidence": config["confidence"],
        }
    )
    folder = (project / "screenshots").resolve()
    seen: dict[str, str] = {}
    examples = []
    for name, (session, split, label) in selection(project).items():
        source = (folder / name).resolve()
        if source.parent != folder or not source.is_file():
            raise ValueError(f"Expected {name} inside screenshots/.")
        source_hash = sha256(source.read_bytes()).hexdigest()
        pixels = prepare_rgb(read_crop(source, equipment.region), equipment.input_size)
        input_hash = sha256(pixels.tobytes()).hexdigest()
        for key in (source_hash, input_hash):
            if key in seen:
                raise ValueError(
                    f"{name} and {seen[key]} have duplicate screenshots or RGB inputs."
                )
            seen[key] = name
        examples.append(Sample(source, session, split, label, source_hash, input_hash, pixels))
    data = Dataset(config, equipment, labels, examples)
    for split in SPLITS:
        if {row.label for row in data.rows(split)} != set(labels):
            raise ValueError(f"Include every preset and unknown in {split}.")
    return data
