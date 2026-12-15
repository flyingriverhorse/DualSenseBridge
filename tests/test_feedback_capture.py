"""Check the exact screen regions used by driving and HUD-free feedback."""

from dataclasses import replace
import json

import pytest
from PIL import Image

from bridge_profiles import game_folders
from dynamic import Pack
import hud_capture


def drive_only(tmp_path):
    source = tmp_path / "profile.json"
    source.write_text(json.dumps({"detection": {"driving": {"enabled": True, "preset": "racing"}}}))
    return Pack(tmp_path / "personal", "driving.exe", source)


def test_driving_only_has_no_hud_or_idle_grabs(monkeypatch, tmp_path):
    calls = []

    def grab(screen, exe, region=None, *, center=False):
        calls.append((exe, region, center))
        return Image.new("RGB", (416, 416))

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    monkeypatch.setattr(hud_capture, "Detector", lambda *_: pytest.fail("No HUD selected"))
    monkeypatch.setattr(hud_capture.CarDetector, "score", lambda *_: .82)
    monitor = hud_capture.Monitor(drive_only(tmp_path))
    monitor.sample(None, 0)
    assert not calls and monitor.car_model is None
    monitor.pedal = True
    monitor.sample(None, 1)
    monitor.sample(None, 1.15)
    assert not monitor.driving.active and calls == [("driving.exe", None, True)]
    monitor.sample(None, 1.4)
    assert monitor.driving.active
    monitor.pedal = False
    monitor.sample(None, 2)
    assert monitor.driving.active and calls == [("driving.exe", None, True)] * 3
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: None)
    monitor.sample(None, 2.6)
    assert not monitor.driving.active and "Paused" in monitor.result[1]


def test_personal_hud_opt_out_never_loads_its_model_or_templates(monkeypatch, tmp_path):
    pack = Pack(tmp_path, "007firstlight.exe", game_folders()["007_first_light"])
    pack.feedback = replace(pack.feedback, hud=False)
    pack.items.append({"name": "unavailable", "icon": "icons/missing.png", "preset": "off"})
    monitor = hud_capture.Monitor(pack)
    assert monitor.detector is None
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: pytest.fail("Unexpected grab"))
    monitor.sample(None, 0)
    monitor.observe(None, 1)
    assert monitor.result[0] is None


def test_missing_driving_model_never_polls_or_leaves_an_active_override(monkeypatch, tmp_path):
    def missing():
        raise OSError("no model")

    monkeypatch.setattr(hud_capture, "CarDetector", missing)
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: Image.new("RGB", (20, 20)))
    monitor = hud_capture.Monitor(drive_only(tmp_path))
    monitor.pedal = True
    monitor.sample(None, 1)
    assert "Driving unavailable" in monitor.result[1]
    assert not monitor.driving.active and monitor.result[0] is None
    monkeypatch.setattr(hud_capture, "grab_game", lambda *a, **kw: pytest.fail("Repeated frame"))
    monitor.sample(None, 2)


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
    assert monitor.car_model is None and "match" in monitor.result[1]
