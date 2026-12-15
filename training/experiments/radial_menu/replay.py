"""Replay a deterministic synthetic wheel stress test on saved gameplay."""

from io import BytesIO
import json
from pathlib import Path
import random

import cv2
from PIL import Image

from src.detection.radial import RadialDetector
from src.games.vision import RadialMenu
from .fixture import wheel

SCREENS = Path(__file__).resolve().parents[2] / "games/007_first_light/cnn/screenshots"
SEED = 4511


def overlay(frame: Image.Image, rng: random.Random) -> Image.Image:
    """Vary the wheel size, segment count, rotation, tint, opacity and JPEG quality."""
    canvas = frame.resize((480, 480))
    count = rng.choice([4, 5, 6, 7, 8, 10, 12])
    size = rng.randrange(207, 452)
    art = wheel(
        rng.randrange(count),
        count,
        rng.randint(0, 89),
        size,
        color=rng.choice(["#f0371c", "#4bb9ed", "#e8e1c4"]),
    )
    start = (canvas.width - size) // 2
    canvas.paste(art, (start, start), Image.new("L", art.size, rng.randint(165, 255)))
    buffer = BytesIO()
    canvas.save(buffer, format="JPEG", quality=rng.randint(50, 98))
    buffer.seek(0)
    with Image.open(buffer) as decoded:
        return decoded.copy()


def replay(folder: Path = SCREENS) -> dict:
    """Measure paired clean and overlaid frames with the desktop detector."""
    frames = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".jpg", ".webp", ".png"})
    if not frames:
        raise ValueError(f"No background images in {folder}")
    detector = RadialDetector(RadialMenu(enabled=True))
    rng = random.Random(SEED)
    false_opens, misses = [], []
    for path in frames:
        with Image.open(path) as original:
            side = min(original.size)
            x, y = (original.width - side) // 2, (original.height - side) // 2
            image = original.crop((x, y, x + side, y + side)).convert("RGB")
        if detector.inspect(image).visible:
            false_opens.append(path.name)
        if not detector.inspect(overlay(image, rng)).visible:
            misses.append(path.name)
    return {
        "seed": SEED,
        "backgrounds": len(frames),
        "false_opens": false_opens,
        "overlays_detected": len(frames) - len(misses),
        "missed_overlays": misses,
    }


if __name__ == "__main__":
    cv2.setNumThreads(1)
    print(json.dumps(replay(), indent=2))
