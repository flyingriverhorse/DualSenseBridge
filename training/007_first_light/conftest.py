"""Local video fixture for the 007 driving and contact datasets."""

from pathlib import Path

import cv2
import numpy as np
import pytest


@pytest.fixture
def video_source(tmp_path: Path) -> Path:
    videos = tmp_path / "raw/videos"
    videos.mkdir(parents=True)
    path = videos / "example.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 30, (160, 90))
    assert writer.isOpened()
    try:
        for i in range(66):
            writer.write(np.full((90, 160, 3), 3 * i, dtype=np.uint8))
    finally:
        writer.release()
    return tmp_path
