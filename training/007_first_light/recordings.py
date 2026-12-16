"""Read the source recordings shared by 007 video datasets."""

import math
from pathlib import Path

import cv2

VIDEOS = Path(__file__).resolve().parent / "raw/videos"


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
