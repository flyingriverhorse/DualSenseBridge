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
    root = Path(__file__).resolve().parents[1] / "training/games/007_first_light/cnn/screenshots"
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
