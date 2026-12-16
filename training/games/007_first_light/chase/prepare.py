"""Prepare the 007 gameplay views for the shared driving trainer."""

import argparse
import csv
from pathlib import Path
import shutil
from typing import TYPE_CHECKING

import cv2

from training.cli_paths import workspace_path

if TYPE_CHECKING:
    from recordings import VIDEOS, recording
else:
    from ..recordings import VIDEOS, recording

HERE = Path(__file__).resolve().parent
SCREENSHOTS = HERE.parent / "hud/screenshots"
EXCLUDED = {"qd10-068", "qd10-069", "qd01-006", "rk10-020"}
# The pilot also sampled the on-foot videos every three and five seconds.
BACKGROUND_STEP_MS = {"5QsEmlsb9iU": 3000, "VlEdQKxQY5o": 5000}


def add_screenshots(folder: Path, destination: Path) -> None:
    """Keep the original pixels when converting WebP to a trainer-supported format."""
    for path in folder.iterdir():
        if path.stem in EXCLUDED:
            continue
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            shutil.copyfile(path, destination / path.name)
        elif path.suffix.lower() == ".webp":
            image = cv2.imread(str(path))
            if image is None or not cv2.imwrite(str(destination / f"{path.stem}.png"), image):
                raise OSError(f"Cannot convert {path}")


def driving(source: Path, destination: Path, *, videos: Path = VIDEOS) -> None:
    """Keep the validation recording out of training and include both interval endpoints."""
    plan: dict[str, dict[int, str]] = {}
    with (source / "driving.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["split"] != "train":
                continue
            start, end = int(row["start_s"]) * 1000, int(row["end_s"]) * 1000
            label = row["label"]
            if label not in ("background", "chase") or not 0 <= start < end:
                raise ValueError(f"Invalid training interval: {row}")
            frames = plan.setdefault(row["video_id"], {})
            for ms in range((start + 299) // 300 * 300, end + 1, 300):
                if ms in frames:
                    raise ValueError(f"Overlapping intervals at {ms} ms")
                frames[ms] = label

    destination.mkdir(parents=True)
    for label in ("background", "chase"):
        (destination / label).mkdir()
    for name in BACKGROUND_STEP_MS:
        plan.setdefault(name, {})
    for name, frames in plan.items():
        video = recording(videos, name)
        try:
            fps = video.get(cv2.CAP_PROP_FPS)
            if name in BACKGROUND_STEP_MS:
                length = int(video.get(cv2.CAP_PROP_FRAME_COUNT) * 1000 / fps)
                frames = dict.fromkeys(range(0, length, BACKGROUND_STEP_MS[name]), "background")
            index = -1
            for ms, label in sorted(frames.items()):
                target = round(ms * fps / 1000)
                while index < target:
                    if not video.grab():
                        raise ValueError(f"{name} ended before {ms} ms")
                    index += 1
                ok, image = video.retrieve()
                if not ok:
                    raise ValueError(f"Cannot read {name} at {ms} ms")
                h, w = image.shape[:2]
                x = (w - h) // 2
                square = cv2.resize(image[:, x : x + h], (128, 128), interpolation=cv2.INTER_AREA)
                path = destination / label / f"{name}_{ms:07d}.jpg"
                if not cv2.imwrite(str(path), square, [cv2.IMWRITE_JPEG_QUALITY, 94]):
                    raise OSError(f"Cannot write {path}")
        finally:
            video.release()
    add_screenshots(SCREENSHOTS, destination / "background")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        output = workspace_path(parser, args.destination)
        driving(HERE, output)
    except (OSError, ValueError, cv2.error) as exc:
        parser.error(str(exc))
