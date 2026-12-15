"""Check the frozen open/closed menu detector against the saved RDR2 frames."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import cv2
from PIL import Image

from src.detection.dynamic import bounds
from src.detection.radial import RadialDetector
from src.games.vision import RadialMenu

from .data import Frame, LABELS, ROOT, SPLITS, audit, load


def detector(folder: Path) -> RadialDetector:
    """Load the desktop detector with the checked model and its original settings."""
    report = json.loads((folder / "training.json").read_text(encoding="utf-8"))
    task = report["task"]
    path = folder / "menu.onnx"
    if (
        tuple(task["labels"]) != LABELS
        or sha256(path.read_bytes()).hexdigest() != report["model_sha256"]
    ):
        raise ValueError("The menu export and training record disagree.")
    config = RadialMenu(
        enabled=True,
        region=tuple(task["region"]),
        model=path.name,
        input_size=tuple(task["size"]),
        open_threshold=task["confidence"],
    )
    return RadialDetector(config, model_path=path)


def crop(image: Image.Image, region: tuple) -> Image.Image:
    """Apply the same rounding as desktop window capture."""
    x, y, w, h = bounds((0, 0, *image.size), region)
    return image.crop((x, y, x + w, y + h)).convert("RGB")


def partial_views() -> dict[str, tuple[float, float, float, float]]:
    """Simulate four different incomplete captures before applying the profile rectangle."""
    return {
        "left_cut": (0.18, 0.075, 0.74, 0.87),
        "right_cut": (0.08, 0.075, 0.74, 0.87),
        "top_cut": (0.10, 0.14, 0.80, 0.82),
        "centered": (0.07, 0.05, 0.86, 0.90),
    }


def measure(frames: list[Frame], folder: Path = ROOT / "models") -> dict[str, Counter[str]]:
    """Count complete screenshots and simulated partial views separately."""
    model = detector(folder)
    results: dict[str, Counter[str]] = {split: Counter() for split in (*SPLITS[2:], "crops")}
    for frame in frames:
        if frame.split not in SPLITS[2:]:
            continue
        with Image.open(frame.path) as source:
            views = [source, *(crop(source, view) for view in partial_views().values())]
            for i, view in enumerate(views):
                counts = results[frame.split if i == 0 else "crops"]
                opened = model.inspect(crop(view, model.config.region)).visible
                counts[frame.menu] += 1
                if opened != (frame.menu == "open"):
                    counts["false_open" if opened else "missed"] += 1
    return results


if __name__ == "__main__":
    cv2.setNumThreads(1)
    rows = load()
    print("Verified screenshots", audit(rows))
    print(json.dumps(measure(rows), indent=2))
