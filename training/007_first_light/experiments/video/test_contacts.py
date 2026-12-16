"""Verify the archived contact annotations using a generated clip."""

import csv
from importlib import import_module
from pathlib import Path

import cv2
import pytest

experiment = import_module("training.007_first_light.experiments.video.prepare")


def test_one_session_contains_several_contact_types(video_source: Path) -> None:
    rows = (
        "video_id,start_ms,end_ms,split,landed_ms,blocked_ms,received_ms\n"
        "example,500,1500,train,650,850,1200\n"
        "example,1500,2000,train,,,\n"
    )
    (video_source / "contacts.csv").write_text(rows)
    output = video_source / "clips"
    experiment.contacts(video_source, output, videos=video_source / "raw/videos")
    with (output / "labels.csv").open(newline="") as stream:
        fight, miss = csv.DictReader(stream)
    fields = ("contacts_ms", "blocked_ms", "received_ms")
    assert [fight[key] for key in fields] == ["150", "350", "700"]
    assert all(not miss[key] for key in fields)
    video = cv2.VideoCapture(str(output / fight["file"]))
    try:
        assert video.get(cv2.CAP_PROP_FPS) == 20
        assert video.get(cv2.CAP_PROP_FRAME_COUNT) == 20
    finally:
        video.release()
    with pytest.raises(FileExistsError):
        experiment.contacts(video_source, output, videos=video_source / "raw/videos")
    (video_source / "contacts.csv").write_text(rows.replace("2000,train", "2000,test"))
    with pytest.raises(ValueError, match="single split"):
        experiment.contacts(
            video_source, video_source / "mixed", videos=video_source / "raw/videos"
        )
