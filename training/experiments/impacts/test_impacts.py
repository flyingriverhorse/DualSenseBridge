"""Use generated video frames only. No game, screen or controller access."""

import json
from pathlib import Path
from shutil import copyfile

import cv2
import numpy as np
import pytest

from training.experiments.impacts import train as impacts


def video(path: Path, offset: int) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"MJPG"), 20, (160, 90))
    assert writer.isOpened()
    try:
        for i in range(12):
            writer.write(np.full((90, 160, 3), offset + i * 10, dtype=np.uint8))
    finally:
        writer.release()


def test_windows_end_at_current_frame_and_restart_per_clip(tmp_path: Path) -> None:
    path = tmp_path / "input.avi"
    video(path, 10)
    clip = impacts.read_clip(path, {250: "landed"})
    assert clip.times == list(range(100, 551, 50))
    np.testing.assert_allclose(clip.windows[3, :, 0, 0], [40, 50, 60], atol=2)
    for stamp in (20, 600):
        with pytest.raises(ValueError):
            impacts.read_clip(path, {stamp: "landed"})
    with pytest.raises(ValueError, match="Duplicate"):
        impacts.annotations({"file": "input.avi", "contacts_ms": "250", "blocked_ms": "250"})


def test_score_edges_count_single_pulses_misses_and_latency() -> None:
    clip = impacts.Clip(
        "test", dict.fromkeys([150, 400, 575], "landed"), list(range(100, 601, 50)), np.empty(0)
    )
    scores = [0.1, 0.1, 0.9, 0.95, 0.6, 0.9, 0.1, 0.1, 0.95, 0.1, 0.9]
    report = impacts.events(clip, [np.array([1 - p, p]) for p in scores])
    assert report["delay_ms"] == [50, 25]
    assert report["missed_ms"] == [400]
    assert report["false_pulses_ms"] == [500]


def test_contact_intensity_and_rearming_after_class_changes() -> None:
    clip = impacts.Clip(
        "test",
        {100: "blocked", 250: "landed", 350: "received", 450: "blocked"},
        list(range(100, 451, 50)),
        np.empty(0),
    )
    report = impacts.events(clip, list(np.eye(4)[[2, 1, 0, 1, 0, 3, 0, 3]]))
    assert [p["strength"] for p in report["pulses"]] == ["light", "normal", "strong", "strong"]
    assert report["pulses"][-1] == {
        "ms": 450,
        "expected": "blocked",
        "predicted": "received",
        "strength": "strong",
    }


def test_pilot_without_blocks_preserves_received_strength() -> None:
    classes = ("none", "landed", "received")
    clip = impacts.Clip("incoming", {150: "received"}, [100, 150], np.empty(0))
    assert clip.label(150, classes) == 2
    replay = impacts.events(clip, [np.eye(3)[0], np.eye(3)[2]], classes)
    assert replay["pulses"] == [
        {"ms": 150, "expected": "received", "predicted": "received", "strength": "strong"}
    ]


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    video(tmp_path / "one.avi", 10)
    video(tmp_path / "two.avi", 50)
    path = tmp_path / "labels.csv"
    path.write_text("file,session,split,contacts_ms\none.avi,a,train,250\ntwo.avi,b,test,350\n")
    return path


def test_no_session_or_file_overlap(manifest: Path) -> None:
    rows = manifest.read_text()
    manifest.write_text(rows.replace(",b,test", ",a,test"))
    with pytest.raises(ValueError, match="session"):
        impacts.load(manifest)
    manifest.write_text(rows)
    copyfile(manifest.parent / "one.avi", manifest.parent / "two.avi")
    with pytest.raises(ValueError, match="duplicate"):
        impacts.load(manifest)


@pytest.mark.parametrize("extended", [False, True])
def test_offline_export_and_replay(manifest: Path, tmp_path: Path, extended: bool) -> None:
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    run = tmp_path / "experiment"
    if extended:
        manifest.write_text(
            "file,session,split,contacts_ms,blocked_ms,received_ms\n"
            "one.avi,a,train,250,100,450\ntwo.avi,b,test,350,150,500\n"
        )
    with torch.random.fork_rng(devices=[]):
        report = impacts.train(manifest, run, 1)
    assert len(report) == 1 and report[0]["file"] == "two.avi"
    assert len(report[0]["delay_ms"]) + len(report[0]["missed_ms"]) == (3 if extended else 1)
    classes = ["none", "landed", "blocked", "received"] if extended else ["none", "landed"]
    assert json.loads((run / "classes.json").read_text()) == classes
    assert (run / "impacts.onnx").is_file()
    assert json.loads((run / "replay.json").read_text()) == report
    with pytest.raises(FileExistsError):
        impacts.train(manifest, run, 1)
