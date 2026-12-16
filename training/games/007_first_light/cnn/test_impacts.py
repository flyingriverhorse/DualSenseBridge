"""Use generated video frames only. No game, screen or controller access."""

from importlib import import_module
import json
from pathlib import Path
from shutil import copyfile

import cv2
import numpy as np
import pytest

impacts = import_module("training.games.007_first_light.experiments.impacts")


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
    clip = impacts.read_clip(path, [250])
    assert clip.times == list(range(100, 551, 50))
    np.testing.assert_allclose(clip.windows[3, :, 0, 0], [40, 50, 60], atol=2)
    for stamps in ([20], [600], [250, 250]):
        with pytest.raises(ValueError):
            impacts.read_clip(path, stamps)


def test_score_edges_count_single_pulses_misses_and_latency() -> None:
    clip = impacts.Clip("test", [150, 400, 575], list(range(100, 601, 50)), np.empty(0))
    scores = [0.1, 0.1, 0.9, 0.95, 0.6, 0.9, 0.1, 0.1, 0.95, 0.1, 0.9]
    assert impacts.events(clip, scores) == {
        "file": "test",
        "delay_ms": [50, 25],
        "missed_ms": [400],
        "false_pulses_ms": [500],
    }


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


def test_offline_export_and_replay(manifest: Path, tmp_path: Path) -> None:
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    run = tmp_path / "experiment"
    with torch.random.fork_rng(devices=[]):
        report = impacts.train(manifest, run, 1)
    assert len(report) == 1 and report[0]["file"] == "two.avi"
    assert len(report[0]["delay_ms"]) + len(report[0]["missed_ms"]) == 1
    assert (run / "impacts.onnx").is_file()
    assert json.loads((run / "replay.json").read_text()) == report
    with pytest.raises(FileExistsError):
        impacts.train(manifest, run, 1)
