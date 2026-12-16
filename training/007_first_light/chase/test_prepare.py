"""Check labeled 007 driving intervals against a generated recording."""

from importlib import import_module
from pathlib import Path

import cv2
import numpy as np

chase = import_module("training.007_first_light.chase.prepare")


def test_only_training_intervals_and_reviewed_screenshots(video_source: Path, monkeypatch) -> None:
    (video_source / "driving.csv").write_text(
        "video_id,split,start_s,end_s,label\n"
        "example,train,0,1,background\n"
        "example,train,1,2,chase\n"
        "unavailable,validation,0,2,chase\n"
    )
    images = video_source / "screenshots"
    images.mkdir()
    for name in ("qd10-068.jpg", "negative.webp"):
        assert cv2.imwrite(str(images / name), np.zeros((90, 160, 3), np.uint8))
    monkeypatch.setattr(chase, "SCREENSHOTS", images)
    monkeypatch.setattr(chase, "BACKGROUND_STEP_MS", {})
    output = video_source / "driving"
    chase.driving(video_source, output, videos=video_source / "raw/videos")
    assert len(list((output / "chase").iterdir())) == 3
    assert len(list((output / "background").iterdir())) == 5
    assert (output / "background/negative.png").is_file()
    sample = cv2.imread(str(output / "chase/example_0001200.jpg"))
    assert sample is not None and sample.shape == (128, 128, 3)
