"""Check the saved visibility model and the separate desktop cursor reader."""

from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

import cv2
from PIL import Image

from src.detection.dynamic import bounds
from src.detection.radial import RadialDetector
from src.games.bridge_profiles import game_folders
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


def replay_inputs(image: Image.Image, region: tuple, *, partial: bool):
    """Apply capture and model rounding separately and keep the original coordinates."""
    window = (0, 0, *image.size)
    views = {"full": window}
    if partial:
        views.update({name: bounds(window, area) for name, area in partial_views().items()})
    for name, capture in views.items():
        box = bounds(capture, region)
        x, y, w, h = box
        yield name, box, image.crop((x, y, x + w, y + h)).convert("RGB")


def partial_views() -> dict[str, tuple[float, float, float, float]]:
    """Simulate four different incomplete captures before applying the profile rectangle."""
    return {
        "left_cut": (0.18, 0.075, 0.74, 0.87),
        "right_cut": (0.08, 0.075, 0.74, 0.87),
        "top_cut": (0.10, 0.14, 0.80, 0.82),
        "centered": (0.07, 0.05, 0.86, 0.90),
    }


def measure_cursor(frames: list[Frame]) -> Counter[str]:
    """Score the shipped profile on all reviewed images, including all closed menus."""
    manifest = game_folders()["red_dead_redemption_2"]
    profile = json.loads(manifest.read_text(encoding="utf-8"))
    config = RadialMenu().override(profile["detection"]["radial"])
    reader = RadialDetector(config, model_path=manifest.with_name(config.model))
    with (ROOT / "csv/wheel_tabs.csv").open(newline="", encoding="utf-8") as file:
        expected = {r["file"]: (r["selected_direction"], r["preset"]) for r in csv.DictReader(file)}
    result: Counter[str] = Counter()
    for frame in frames:
        target, preset = expected.get(frame.path.name, ("", ""))
        with Image.open(frame.path) as source:
            reading = reader.inspect_window(source)
        if reading.visible != (frame.menu == "open"):
            result["wrong_visibility"] += 1
        if (reading.preset or "") != preset:
            result["wrong_preset" if reading.preset else "missed_preset"] += 1
        elif preset:
            result["correct_preset"] += 1
        elif target:
            result["direction_only"] += 1
        if (reading.highlight or "") != target:
            result["wrong_direction" if reading.highlight else "missed_direction"] += 1
        elif target:
            result["correct_direction"] += 1
        elif frame.menu == "open":
            result["other_tab_ignored"] += 1
        else:
            result["closed_ignored"] += 1
    return result


def measure(frames: list[Frame], folder: Path = ROOT / "models") -> dict[str, Counter[str]]:
    """Count complete screenshots and simulated partial views separately."""
    model = detector(folder)
    results: dict[str, Counter[str]] = {split: Counter() for split in (*SPLITS[2:], "crops")}
    for frame in frames:
        if frame.split not in SPLITS[2:]:
            continue
        with Image.open(frame.path) as source:
            for name, _, view in replay_inputs(source, model.config.region, partial=True):
                counts = results[frame.split if name == "full" else "crops"]
                opened = model.inspect(view).visible
                counts[frame.menu] += 1
                if opened != (frame.menu == "open"):
                    counts["false_open" if opened else "missed"] += 1
    return results


if __name__ == "__main__":
    cv2.setNumThreads(1)
    rows = load()
    print("Verified screenshots", audit(rows))
    print(json.dumps(measure(rows), indent=2))
    print("Desktop cursor on all reviewed frames")
    print(json.dumps(measure_cursor(rows), indent=2))
