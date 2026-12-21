"""Replay a full-window recording through the desktop profile without a controller."""

import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from PIL import Image

from src.detection.dynamic import Pack, bounds
from src.detection.manager import DetectionManager


PROFILE = Path(__file__).resolve().parents[2] / "profiles/resident_evil_requiem/profile.json"


def replay(video: Path) -> None:
    with TemporaryDirectory() as local:
        manager = DetectionManager(Pack(Path(local), "re9.exe", PROFILE))
        if manager.warnings:
            raise ValueError(manager.warnings)
        capture = cv2.VideoCapture(str(video))
        try:
            fps = capture.get(cv2.CAP_PROP_FPS)
            if not capture.isOpened() or not math.isfinite(fps) or fps <= 0:
                raise ValueError(f"Cannot read the frame rate of {video}")
            stride = max(1, round(0.08 * fps))
            index = 0
            previous = ""
            while capture.grab():
                now = index / fps
                index += 1
                if (index - 1) % stride:
                    continue
                ok, frame = capture.retrieve()
                if not ok:
                    raise ValueError(f"Unreadable frame {index - 1}")

                def grab(region: tuple) -> Image.Image:
                    height, width = frame.shape[:2]
                    x, y, w, h = bounds((0, 0, width, height), region)
                    return Image.fromarray(
                        cv2.cvtColor(frame[y : y + h, x : x + w], cv2.COLOR_BGR2RGB)
                    )

                manager.process(grab, now)
                status = manager.output().status.split(" · match ")[0]
                if status != previous:
                    print(f"{now:8.2f}s  {status}")
                    previous = status
        finally:
            capture.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    args = parser.parse_args()
    try:
        replay(args.video)
    except (OSError, ValueError, cv2.error) as error:
        parser.exit(1, f"Replay failed. {error}\n")
