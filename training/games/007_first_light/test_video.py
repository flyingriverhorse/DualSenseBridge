"""Exercise the 007 annotations without a gameplay recording."""

import csv
from importlib import import_module
from pathlib import Path

import cv2
import numpy as np
import pytest

from training.experiments.impacts.train import annotations, read_clip

chase = import_module("training.games.007_first_light.chase.prepare")
experiment = import_module("training.games.007_first_light.experiments.video.prepare")


@pytest.fixture
def source(tmp_path: Path) -> Path:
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


def test_one_session_contains_several_contact_types(source: Path) -> None:
    rows = (
        "video_id,start_ms,end_ms,split,landed_ms,blocked_ms,received_ms\n"
        "example,500,1500,train,650,850,1200\n"
        "example,1500,2000,train,,,\n"
    )
    (source / "contacts.csv").write_text(rows)
    output = source / "clips"
    experiment.contacts(source, output, videos=source / "raw/videos")
    with (output / "labels.csv").open(newline="") as stream:
        fight, miss = csv.DictReader(stream)
    assert annotations(fight) == {150: "landed", 350: "blocked", 700: "received"}
    assert read_clip(output / fight["file"], annotations(fight)).times[-1] == 950
    assert not annotations(miss)
    with pytest.raises(FileExistsError):
        experiment.contacts(source, output, videos=source / "raw/videos")
    (source / "contacts.csv").write_text(rows.replace("2000,train", "2000,test"))
    with pytest.raises(ValueError, match="single split"):
        experiment.contacts(source, source / "mixed", videos=source / "raw/videos")


def test_only_training_intervals_and_reviewed_screenshots(source: Path, monkeypatch) -> None:
    (source / "driving.csv").write_text(
        "video_id,split,start_s,end_s,label\n"
        "example,train,0,1,background\n"
        "example,train,1,2,chase\n"
        "unavailable,validation,0,2,chase\n"
    )
    images = source / "screenshots"
    images.mkdir()
    for name in ("qd10-068.jpg", "negative.webp"):
        assert cv2.imwrite(str(images / name), np.zeros((90, 160, 3), np.uint8))
    monkeypatch.setattr(chase, "SCREENSHOTS", images)
    monkeypatch.setattr(chase, "BACKGROUND_STEP_MS", {})
    output = source / "driving"
    chase.driving(source, output, videos=source / "raw/videos")
    assert len(list((output / "chase").iterdir())) == 3
    assert len(list((output / "background").iterdir())) == 5
    assert (output / "background/negative.png").is_file()
    sample = cv2.imread(str(output / "chase/example_0001200.jpg"))
    assert sample is not None and sample.shape == (128, 128, 3)
