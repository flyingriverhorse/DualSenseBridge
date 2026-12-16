"""Recreate clips for the archived 007 contact experiment."""

import argparse
import csv
from pathlib import Path
from typing import TYPE_CHECKING

import cv2

from training.cli_paths import workspace_path

if TYPE_CHECKING:
    from recordings import VIDEOS, recording
else:
    from ...recordings import VIDEOS, recording

HERE = Path(__file__).resolve().parent


def contacts(source: Path, destination: Path, *, videos: Path = VIDEOS) -> None:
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
            video = recording(videos, name)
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
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        output = workspace_path(parser, args.destination)
        contacts(HERE, output)
    except (OSError, ValueError, cv2.error) as exc:
        parser.error(str(exc))
