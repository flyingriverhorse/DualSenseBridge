"""Rebuild the 007 video trial inputs for the shared driving and contact trainers."""

import argparse
import csv
import math
from pathlib import Path
import shutil

import cv2

from training.cli_paths import workspace_path

HERE = Path(__file__).resolve().parent
SCREENSHOTS = HERE.parents[1] / "cnn/screenshots"
EXCLUDED = {"qd10-068", "qd10-069", "qd01-006", "rk10-020"}
# The pilot also sampled the on-foot videos every three and five seconds.
BACKGROUND_STEP_MS = {"5QsEmlsb9iU": 3000, "VlEdQKxQY5o": 5000}


def recording(folder: Path, video_id: str) -> cv2.VideoCapture:
    path = (folder / f"{video_id}.mp4").resolve()
    if path.parent != folder.resolve() or path.stem != video_id or not path.is_file():
        raise ValueError(f"Expected {video_id}.mp4 inside {folder}")
    video = cv2.VideoCapture(str(path))
    fps = video.get(cv2.CAP_PROP_FPS)
    if not math.isfinite(fps) or fps < 20:
        video.release()
        raise ValueError(f"Expected a readable video at 20 fps or more: {path}")
    return video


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


def driving(source: Path, destination: Path) -> None:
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
        video = recording(source / "raw/videos", name)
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


def contacts(source: Path, destination: Path) -> None:
    """Convert absolute video times to one manifest with clip-relative contact times."""
    destination.mkdir(parents=True)
    sessions: dict[str, str] = {}
    with (
        (source / "contacts.csv").open(encoding="utf-8-sig", newline="") as stream,
        (destination / "labels.csv").open("w", encoding="utf-8", newline="") as labels,
    ):
        writer = csv.writer(labels)
        writer.writerow(["file", "session", "split", "contacts_ms", "blocked_ms", "received_ms"])
        for row in csv.DictReader(stream):
            name, split = row["video_id"], row["split"]
            if split not in ("train", "test") or sessions.setdefault(name, split) != split:
                raise ValueError(f"Keep {name} in a single split")
            start, end = int(row["start_ms"]), int(row["end_ms"])
            path = destination / f"{name}_{start}.avi"
            if not 0 <= start < end or start % 50 or end % 50 or path.exists():
                raise ValueError(f"Expected a unique clip on a 50 ms grid: {row}")
            offsets = []
            for key in ("landed_ms", "blocked_ms", "received_ms"):
                times = [int(value) for value in row.get(key, "").split()]
                if any(t < start + 100 or t > end - 50 for t in times):
                    raise ValueError(f"Check {key} in {path.name}")
                offsets.append(" ".join(str(t - start) for t in times))
            video = recording(source / "raw/videos", name)
            clip = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"MJPG"), 20, (384, 216))
            try:
                fps = video.get(cv2.CAP_PROP_FPS)
                index = round(start * fps / 1000)
                if not clip.isOpened() or not video.set(cv2.CAP_PROP_POS_FRAMES, index):
                    raise OSError(f"Cannot open clip at {start} ms in {name}")
                for ms in range(start, end, 50):
                    target = round(ms * fps / 1000)
                    while index < target:
                        video.grab()
                        index += 1
                    ok, image = video.read()
                    if not ok:
                        raise ValueError(f"Cannot read {name} at {ms} ms")
                    index += 1
                    small = cv2.resize(image, (384, 216), interpolation=cv2.INTER_AREA)
                    # Preserve the pilot's JPEG thumbnail step before writing the MJPEG clip.
                    _, data = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    thumbnail = cv2.imdecode(data, cv2.IMREAD_COLOR)
                    if thumbnail is None:
                        raise OSError(f"Cannot decode thumbnail for {name} at {ms} ms")
                    clip.write(thumbnail)
            finally:
                clip.release()
                video.release()
            writer.writerow([path.name, name, split, *offsets])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("driving", "contacts"))
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        output = workspace_path(parser, args.destination)
        (driving if args.task == "driving" else contacts)(HERE, output)
    except (OSError, ValueError, cv2.error) as exc:
        parser.error(str(exc))
