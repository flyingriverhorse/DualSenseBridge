"""Check the exact screen regions used by driving and HUD-free feedback."""

from dataclasses import replace
import json
from pathlib import Path

import pytest
from PIL import Image

from src.games.bridge_profiles import game_folders
from src.detection.dynamic import Pack
from src.detection import hud_capture


def drive_only(tmp_path, *, pedal_required=True):
    source = tmp_path / "profile.json"
    source.write_text(json.dumps({"detection": {"driving": {"enabled": True, "preset": "racing",
                                                            "require_pedal": pedal_required}}}))
    return Pack(tmp_path / "personal", "driving.exe", source)


def test_driving_only_has_no_hud_or_idle_grabs(monkeypatch, tmp_path):
    calls = []

    def grab(screen, exe, region=None, *, center=False):
        calls.append((exe, region, center))
        return Image.new("RGB", (416, 416))

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    monkeypatch.setattr("src.detection.manager.Detector", lambda *_: pytest.fail("No HUD selected"))
    monkeypatch.setattr("src.detection.manager.CarDetector.score", lambda *_: .82)
    monitor = hud_capture.Monitor(drive_only(tmp_path))
    monitor.sample(None, 0)
    assert not calls and monitor.manager.car_model is None
    monitor.pedal = True
    monitor.sample(None, 1)
    monitor.sample(None, 1.15)
    assert not monitor.manager.driving.active and calls == [("driving.exe", None, True)]
    monitor.sample(None, 1.4)
    assert monitor.manager.driving.active
    monitor.pedal = False
    monitor.sample(None, 2)
    assert monitor.manager.driving.active and calls == [("driving.exe", None, True)] * 3
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: None)
    monitor.sample(None, 2.6)
    assert not monitor.manager.driving.active and "Paused" in monitor.manager.result[1]


def test_personal_hud_opt_out_never_loads_its_model_or_templates(monkeypatch, tmp_path):
    pack = Pack(tmp_path, "007firstlight.exe", game_folders()["007_first_light"])
    pack.feedback = replace(pack.feedback, hud=False, drive_requires_pedal=True)
    pack.items.append({"name": "unavailable", "icon": "icons/missing.png", "preset": "off"})
    monitor = hud_capture.Monitor(pack)
    assert monitor.manager.detector is None
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: pytest.fail("Unexpected grab"))
    monitor.sample(None, 0)
    monitor.manager.observe(None, 1)
    assert monitor.manager.result[0] is None


@pytest.mark.parametrize("pedal_required", [True, False])
def test_real_chase_frames_trigger_driving_without_an_icon_region(monkeypatch, tmp_path, pedal_required):
    """Replay the same center squares as Windows capture, using the shipped NanoDet weights."""
    root = Path(__file__).resolve().parents[1] / "training/games/007_first_light/hud/screenshots"
    frames = iter(["qd10-068.jpg", "qd10-069.jpg", None, None])

    def replay(screen, exe, region=None, *, center=False):
        assert center and region is None and exe == "driving.exe"
        filename = next(frames)
        if filename is None:
            return Image.new("RGB", (576, 576))
        with Image.open(root / filename) as frame:
            w, h = frame.size
            side = min(w, h)
            x, y = (w - side) // 2, (h - side) // 2
            return frame.crop((x, y, x + side, y + side)).convert("RGB")

    monkeypatch.setattr(hud_capture, "grab_game", replay)
    monitor = hud_capture.Monitor(drive_only(tmp_path, pedal_required=pedal_required))
    assert monitor.manager.detector is None
    monitor.pedal = pedal_required
    monitor.sample(None, 1)
    assert not monitor.manager.driving.active
    monitor.sample(None, 1.4)
    assert monitor.manager.driving.active and "Driving" in monitor.manager.last_match
    monitor.pedal = False
    monitor.sample(None, 2)
    assert monitor.manager.driving.active
    monitor.sample(None, 2.6)
    assert not monitor.manager.driving.active and not monitor.manager.driving_error
    assert list(frames) == []


def test_missing_driving_model_never_polls_or_leaves_an_active_override(monkeypatch, tmp_path):
    def missing():
        raise OSError("no model")

    monkeypatch.setattr("src.detection.manager.CarDetector", missing)
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: Image.new("RGB", (20, 20)))
    monitor = hud_capture.Monitor(drive_only(tmp_path))
    monitor.pedal = True
    monitor.sample(None, 1)
    assert "Driving unavailable" in monitor.manager.result[1]
    assert not monitor.manager.driving.active and monitor.manager.result[0] is None
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: pytest.fail("Repeated frame"))
    monitor.sample(None, 2)


def test_brief_capture_error_retries_but_focus_loss_exits_immediately(monkeypatch, tmp_path):
    monitor = hud_capture.Monitor(drive_only(tmp_path, pedal_required=False))
    frame = Image.new("RGB", (416, 416))
    frames = iter([frame, frame, OSError("Temporary failure"), frame, None])

    def replay(*args, **kwargs):
        image = next(frames)
        if isinstance(image, OSError):
            raise image
        return image

    monkeypatch.setattr(hud_capture, "grab_game", replay)
    monkeypatch.setattr("src.detection.manager.CarDetector.score", lambda *_: .82)
    for now in (0, .4, 1.0):
        monitor.sample(None, now)
    assert monitor.manager.driving.active and "Temporary failure" in monitor.decision().status
    monitor.sample(None, 1.2)
    assert monitor.manager.driving.last_seen == 1.2
    monitor.sample(None, 1.8)
    assert not monitor.manager.driving.active and "Paused" in monitor.decision().status


def test_disabled_driving_source_never_opens_scene_model(tmp_path, monkeypatch):
    pack = Pack(tmp_path, "007firstlight.exe", game_folders()["007_first_light"])
    pack.feedback = replace(pack.feedback, driving=False)
    calls = []

    def grab(screen, exe, region=None, *, center=False):
        calls.append((region, center))
        return Image.new("RGB", (320, 200))

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    monitor = hud_capture.Monitor(pack)
    monitor.pedal = True
    monitor.sample(None, 0)
    assert calls == [(pack.region, False)]
    assert monitor.manager.car_model is None and "match" in monitor.manager.result[1]


def test_profile_chase_model_inherits_across_personal_edits_and_falls_back(tmp_path, monkeypatch):
    pack = drive_only(tmp_path, pedal_required=False)
    profile = tmp_path / "profile.json"
    data = json.loads(profile.read_text())
    data["detection"]["driving"]["model"] = "chase.onnx"
    profile.write_text(json.dumps(data))
    pack = Pack(pack.folder.parent, pack.exe, profile)
    pack.feedback = replace(pack.feedback, drive_preset="driving_rough")
    pack.save()
    saved = json.loads(pack.path.read_text())["detection"]["driving"]
    assert not {"model", "enter_threshold", "keep_threshold"}.intersection(saved)
    pack = Pack(pack.folder.parent, pack.exe, profile)
    assert pack.feedback.drive_model == "chase.onnx"
    with pytest.raises(ValueError):
        pack.feedback.override({"driving": {"model": "../escape.onnx"}})
    with pytest.raises(ValueError):
        pack.feedback.override({"driving": {"enter_threshold": .8, "keep_threshold": .9}})
    missing = hud_capture.Monitor(pack)
    assert missing.manager.chase_path is None and "NanoDet" in missing.manager.warnings
    path = tmp_path / "chase.onnx"
    path.write_bytes(b"bad weights")
    monitor = hud_capture.Monitor(pack)
    assert monitor.manager.chase_path == path
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: Image.new("RGB", (50, 50)))
    monkeypatch.setattr("src.detection.manager.CarDetector.score", lambda *_: .60)
    monitor.sample(None, 0.)
    assert "NanoDet" in monitor.decision().status
    monitor.sample(None, .4)
    assert not monitor.manager.driving.active
    monitor.sample(None, .8)
    assert monitor.decision().item["preset"] == "driving_rough"


def test_same_model_filename_in_two_games_uses_separate_files_and_thresholds(tmp_path, monkeypatch):
    loaded = []

    class Model:
        def __init__(self, path):
            loaded.append(path)

        def score(self, image):
            return .93

    monkeypatch.setattr("src.detection.manager.ChaseModel", Model)
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: Image.new("RGB", (50, 50)))
    for game, threshold, active in [("city", .90, True), ("rally", .97, False)]:
        folder = tmp_path / game
        folder.mkdir()
        (folder / "camera.onnx").touch()
        profile = folder / "profile.json"
        driving = {"enabled": True, "model": "camera.onnx", "enter_threshold": threshold}
        profile.write_text(json.dumps({"detection": {"driving": driving}}))
        pack = Pack(tmp_path / "personal", game + ".exe", profile)
        monitor = hud_capture.Monitor(pack)
        monitor.sample(None, 0)
        monitor.sample(None, .4)
        assert loaded[-1] == folder / "camera.onnx"
        assert monitor.manager.driving.active is active
