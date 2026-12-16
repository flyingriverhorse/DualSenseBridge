"""Game folders, HUD recognition and temporary effects. No hardware needed."""

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.games import bridge_profiles
from src.controller.engine import Engine


def test_catalog_folders_and_legacy(tmp_path, monkeypatch):
    catalog = tmp_path / "profiles/profiles.json"
    catalog.parent.mkdir()
    catalog.write_text('{"legacy": {"preset": "off"}}')
    monkeypatch.setattr(bridge_profiles, "profiles_path", lambda: str(catalog))
    folder = tmp_path / "profiles" / "example"
    folder.mkdir(parents=True)
    (folder / "profile.json").write_text(json.dumps({
        "preset": "bow", "_variants": {"example_soft": {"preset": "light_all"}}}))
    assert bridge_profiles.read_profiles() == {
        "legacy": {"preset": "off"}, "example": {"preset": "bow"},
        "example_soft": {"preset": "light_all"}}


def test_new_game_folders_are_discovered_without_code_changes(tmp_path, monkeypatch):
    from src.windows.game_watch import known_games

    catalog = tmp_path / "profiles/profiles.json"
    catalog.parent.mkdir()
    catalog.write_text('{"_presets": {}, "off": {}}')
    monkeypatch.setattr(bridge_profiles, "profiles_path", lambda: str(catalog))
    for name in ("alpha", "beta"):
        folder = tmp_path / "profiles" / name
        folder.mkdir(parents=True)
        (folder / "profile.json").write_text(json.dumps({"_exe": [name + ".exe"], "preset": "off"}))
    assert known_games(bridge_profiles.read_profiles()) == {"alpha.exe": "alpha", "beta.exe": "beta"}


def test_shipped_catalog():
    from src.windows.game_watch import known_games

    assert "007_first_light" in bridge_profiles.game_folders()
    assert known_games(bridge_profiles.read_profiles())["007firstlight.exe"] == "007_first_light"


def test_rdr2_choices_are_game_specific_and_allow_local_changes(tmp_path):
    """RDR2 has its own English menu labels and never takes suggestions from 007."""
    from src.detection.dynamic import Pack
    from src.windows.game_watch import known_games

    catalog = bridge_profiles.read_profiles()
    key = known_games(catalog)["rdr2.exe"]
    assert key == "red_dead_redemption_2"
    source = bridge_profiles.game_folders()[key]
    pack = Pack(tmp_path, "RDR2.EXE", source)
    assert not pack.enabled
    assert not pack.feedback.controller and not pack.feedback.driving
    assert catalog[key]["preset"] == "off"
    assert len(pack.choices) >= 64
    assert len({name.strip().casefold() for name in pack.choices}) == len(pack.choices)
    assert all(name.strip() == name and name for name in pack.choices)
    assert set(pack.choices.values()) <= catalog["_presets"].keys()
    assert pack.choices["Lancaster Repeater"] == "gun_old"
    assert pack.choices["Pump-Action Shotgun"] == "gun_heavy"
    assert pack.choices["Camera"] == "investigate"
    assert "Service Pistol" not in pack.choices
    pack.region = [.1, .2, .3, .2]
    pack.learn("Camera", "light_all", icon())
    pack.save()
    restored = Pack(tmp_path, "rdr2.exe", source)
    assert restored.item_presets()["Camera"] == "light_all"
    assert restored.choices == pack.choices
    assert restored.item_presets()["Binoculars"] == "investigate"


def test_second_game_loads_its_own_classifier_and_output_mapping(tmp_path):
    """Prove model discovery and preset assignment are independent of the executable."""
    from src.detection.dynamic import Detector, Pack

    source = bridge_profiles.game_folders()["007_first_light"]
    game = tmp_path / "another"
    game.mkdir()
    profile = json.loads(source.read_text(encoding="utf-8"))
    profile["_exe"] = ["another.exe"]
    profile["hud"]["classes"][0] = {"name": "First", "preset": "light_all"}
    path = game / "profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    pack = Pack(tmp_path / "personal", "another.exe", path)
    assert Detector(pack).model is None
    (game / "model.onnx").write_bytes(source.with_name("model.onnx").read_bytes())
    model = Detector(pack).model
    assert model is not None
    result, _ = Detector(pack).match(game_crop("qd01-049.jpg",pack.region))
    assert result == {"name": "First", "preset": "light_all"}


def icon(vertical=False):
    data = np.zeros((24, 32), dtype=np.uint8)
    data[2:22, 12:20] = 220
    if not vertical:
        data = np.rot90(data).copy()
    return Image.fromarray(data).resize((32, 24))


def test_bounds():
    from src.detection.dynamic import bounds
    assert bounds((-100, 50, 200, 80), (.5, .25, .4, .5)) == (0, 70, 80, 40)
    for bad in [(0, 0, 0, .2), (-.1, 0, .1, .2), (.9, 0, .2, .2)]:
        with pytest.raises(ValueError):
            bounds((0, 0, 200, 100), bad)


def test_save_learn_switch_and_reset(tmp_path):
    from src.detection.dynamic import Pack, Detector
    pack = Pack(tmp_path, "Example.exe")
    pack.region = (.3, .4, .1, .2)
    pack.learn("First", "bow", icon())
    pack.learn("Second", "light_all", icon(True))
    pack.enabled = True
    pack.save()
    other = Pack(tmp_path, "other.exe")
    assert not other.items and not other.enabled
    loaded = Pack(tmp_path, "example.exe")
    assert loaded.enabled and tuple(loaded.region) == pack.region
    detector = Detector(loaded)
    assert detector.update(icon(), 0)[0] is None
    assert detector.update(icon().resize((64, 48)), .15)[0]["preset"] == "bow"
    assert detector.update(icon(True), .3)[0]["name"] == "First"
    assert detector.update(icon(True), .45)[0]["name"] == "Second"
    blank = Image.new("L", (32, 24), 100)
    assert detector.update(blank, .6)[0]["name"] == "Second"
    assert detector.update(blank, 2)[0] is None
    loaded.learn("Second", "bow", icon(True))
    assert len(loaded.items) == 2
    assert loaded.items[1]["preset"] == "bow"
    loaded.save()
    assert len(list((loaded.folder / "icons").glob("*.png"))) == 2
    loaded.items.clear()
    loaded.save()
    assert not list((loaded.folder / "icons").glob("*.png"))


def test_reject_blank_ambiguous_and_unsafe(tmp_path):
    from src.detection.dynamic import Pack, Detector
    with pytest.raises(ValueError):
        Pack(tmp_path, "../bad.exe")
    pack = Pack(tmp_path, "test.exe")
    pack.region = (0, 0, .1, .1)
    with pytest.raises(ValueError):
        pack.learn("blank", "off", Image.new("L", (12, 12)))
    pack.learn("one", "bow", icon())
    pack.learn("two", "light_all", icon())
    d = Detector(pack)
    d.update(icon(), 0)
    assert d.update(icon(), .2)[0] is None
    pack.items[0]["icon"] = "../outside.png"
    with pytest.raises(ValueError):
        Detector(pack)


def test_engine_item_is_temporary():
    e = Engine()
    e._pad = object()
    e.set_profile("original", b"a", b"b")
    e.set_item((b"x", b"y"))
    assert e._triggers(1)[:2] == (b"x", b"y")
    assert e.profile_name == "original"
    e._preview = (b"p", b"q")
    assert e._triggers(1)[:2] == (b"p", b"q")
    e._preview = None
    e.set_item(None)
    assert e._triggers(1)[:2] == (b"a", b"b")
    e.set_item((b"x", b"y"))
    e._pad = None
    assert e._triggers(1)[:2] == (None, None)
    e.set_xbox(False)
    e._pad = object()
    assert e._triggers(1)[:2] == (b"a", b"b")


def test_monitor_loses_focus_and_recovers(tmp_path):
    from src.detection.dynamic import Pack
    from src.detection.hud_capture import Monitor
    pack = Pack(tmp_path, "example.exe")
    pack.region = (.3, .4, .1, .2)
    pack.learn("First", "bow", icon())
    pack.learn("Second", "light_all", icon(True))
    monitor = Monitor(pack)
    monitor.manager.observe(icon(), 0)
    monitor.manager.observe(icon(), .15)
    assert monitor.manager.result[0]["preset"] == "bow"
    monitor.manager.observe(None, .16)
    assert monitor.manager.result[0] is None
    monitor.manager.observe(icon(), .2)
    assert monitor.manager.result[0] is None
    monitor.manager.observe(icon(True), .35)
    monitor.manager.observe(icon(True), .5)
    assert monitor.manager.result[0]["preset"] == "light_all"


@pytest.mark.parametrize("require_pedal", [False, True])
def test_car_capture_with_and_without_the_optional_pedal_gate(tmp_path, monkeypatch, require_pedal):
    from dataclasses import replace
    from src.detection import hud_capture
    from src.detection.driving import ChaseModel
    from src.detection.dynamic import Pack
    pack = Pack(tmp_path, "007firstlight.exe", bridge_profiles.game_folders()["007_first_light"])
    if require_pedal:
        pack.feedback = replace(pack.feedback, drive_requires_pedal=True)
    monitor = hud_capture.Monitor(pack)
    training = Path(__file__).resolve().parents[1] / "training/games/007_first_light"
    model = monitor.manager.chase_path
    assert model == pack.shared / "chase.onnx"
    assert model.read_bytes() == (training / "experiments/video/chase.onnx").read_bytes()
    state = monitor.manager.driving
    assert (state.enter_score, state.keep_score) == (.995, .65)
    frames = iter(["rk10-020.jpg", "qd10-068.jpg", "qd10-069.jpg"])
    samples = []

    def capture(screen, exe, region=None, *, center=False):
        samples.append(center)
        if center:
            with Image.open(training / "cnn/screenshots" / next(frames)) as frame:
                x = (frame.width - frame.height) // 2
                return frame.crop((x, 0, x + frame.height, frame.height)).convert("RGB")
        return Image.new("RGB", (416, 416))

    monkeypatch.setattr(hud_capture, "grab_game", capture)
    monitor.sample(None, 0)
    if require_pedal:
        assert samples == [False] and monitor.manager.car_model is None
        monitor.pedal = True
        monitor.sample(None, 1)
    else:
        assert samples == [False, True] and monitor.manager.car_model is not None
    assert not monitor.manager.driving.active
    samples.clear()
    start = 1.4 if require_pedal else .4
    monitor.sample(None, start)
    assert monitor.manager.driving.active and samples == [False, True]
    assert isinstance(monitor.manager.car_model, ChaseModel)
    assert monitor.decision().item["preset"] == "racing" and not monitor.manager.warnings
    monitor.pedal = False
    monitor.sample(None, start + .6)
    assert state.active and state.last_seen == start + .6 and samples[-1]
    monkeypatch.setattr(hud_capture, "grab_game", lambda *args, **kwargs: None)
    monitor.sample(None, 3)
    assert not monitor.manager.driving.active


def test_missing_car_model_preserves_hud_detection(tmp_path, monkeypatch):
    from src.detection import hud_capture
    from src.detection.dynamic import Pack
    monitor = hud_capture.Monitor(Pack(tmp_path, "007firstlight.exe",
                                      bridge_profiles.game_folders()["007_first_light"]))
    def missing(*args):
        raise OSError("no model")
    monkeypatch.setattr("src.detection.manager.ChaseModel", missing)
    monkeypatch.setattr("src.detection.manager.CarDetector", missing)
    monkeypatch.setattr(hud_capture, "grab_game", lambda *args, **kwargs: icon())
    monitor.pedal = True
    monitor.sample(None, 1)
    assert "using NanoDet" in monitor.decision().status
    monitor.sample(None, 1.4)
    assert "Driving unavailable" in monitor.manager.result[1]
    assert "match" in monitor.manager.result[1]
    assert not monitor.manager.driving.active


def test_imported_templates_stay_local(tmp_path):
    from src.detection.dynamic import Pack, Detector
    original = Pack(tmp_path / "source", "test.exe")
    original.region = (.3, .4, .1, .2)
    original.learn("First", "bow", icon())
    original.enabled = True
    original.save()
    copied = Pack(tmp_path / "dest", "test.exe", original.path)
    assert not copied.enabled
    copied.save()
    reloaded = Pack(tmp_path / "dest", "test.exe")
    assert Detector(reloaded).match(icon())[0]["preset"] == "bow"
    assert reloaded.origin != original.origin


def test_007_preconfigured_and_opt_in(tmp_path):
    from src.detection.dynamic import Pack, Detector
    from src.windows.game_watch import known_games
    catalog = bridge_profiles.read_profiles()
    exe = "007firstlight.exe"
    key = known_games(catalog)[exe]
    source = bridge_profiles.game_folders()[key]
    pack = Pack(tmp_path, exe, source)
    assert pack.hud and not pack.enabled
    assert len(pack.choices) >= 20
    assert pack.choices["Service Pistol"] == "gun_semi"
    assert pack.choices["SB-10 SMG"] == "gun_auto"
    assert set(pack.choices.values()) <= catalog["_presets"].keys()
    d = Detector(pack)
    for level in (0, 130, 255):
        assert d.match(Image.new("RGB", (480, 240), (level,) * 3))[0] is None
    pack.enabled = True
    pack.save()
    restored = Pack(tmp_path, exe, source)
    assert restored.enabled and restored.hud and restored.region == pack.region
    assert restored.choices == pack.choices


def test_capture_waits_and_never_grabs_wrong_window(monkeypatch):
    from src.detection import hud_capture
    from types import SimpleNamespace
    calls = []
    user = SimpleNamespace(GetForegroundWindow=lambda: 1, IsIconic=lambda _: False)
    monkeypatch.setattr(hud_capture.ctypes, "windll", SimpleNamespace(user32=user), raising=False)
    monkeypatch.setattr(hud_capture, "foreground_exe", lambda hwnd: "other.exe")
    assert hud_capture.grab_game(SimpleNamespace(grab=calls.append), "game.exe") is None
    assert not calls
    assert hud_capture.capture_status("game.exe", "other.exe") == "Waiting for game.exe · in front: other.exe"


def test_vehicle_capture_centers_square_and_discards_frame_on_focus_loss(monkeypatch):
    from src.detection import hud_capture
    import ctypes
    from ctypes import wintypes
    from types import SimpleNamespace

    def rect(hwnd, ptr):
        area = ctypes.cast(ptr, ctypes.POINTER(wintypes.RECT)).contents
        area.right, area.bottom = 2560, 1080
        return True

    def origin(hwnd, ptr):
        point = ctypes.cast(ptr, ctypes.POINTER(wintypes.POINT)).contents
        point.x, point.y = -2560, 40
        return True

    windows = iter([1, 1, 1, 1, 1, 2])
    user = SimpleNamespace(GetForegroundWindow=lambda: next(windows), IsIconic=lambda _: False,
                           GetClientRect=rect, ClientToScreen=origin)
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(user32=user), raising=False)
    monkeypatch.setattr(hud_capture, "foreground_exe", lambda hwnd: "game.exe")
    monkeypatch.setattr(hud_capture, "read_frame", lambda screen, box: box)
    assert hud_capture.grab_game(None, "game.exe", center=True) == (-1820, 40, 1080, 1080)
    assert hud_capture.grab_game(None, "game.exe", center=True) is None


def test_capture_fallback_skips_black_frame(monkeypatch):
    from src.detection import hud_capture
    from types import SimpleNamespace
    from PIL import ImageGrab
    screen = SimpleNamespace(grab=lambda box: SimpleNamespace(size=(32, 24), bgra=bytes(32 * 24 * 4)))
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox, all_screens: icon())
    assert hud_capture.read_frame(screen, (10, 20, 32, 24)).getbbox()
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox, all_screens: Image.new("RGB", (32, 24)))
    with pytest.raises(ValueError, match="borderless"):
        hud_capture.read_frame(screen, (10, 20, 32, 24))


def test_007_detector_responds_to_position_and_scale(tmp_path):
    from src.detection.dynamic import Pack, Detector
    from PIL import ImageDraw
    pack = Pack(tmp_path, "007firstlight.exe", bridge_profiles.game_folders()["007_first_light"])
    detector = Detector(pack)
    assert detector.model is not None
    sample = Image.new("L", (540, 248))
    draw = ImageDraw.Draw(sample)
    draw.rectangle((240, 84, 359, 95), fill=255)
    draw.rectangle((321, 94, 355, 101), fill=255)
    draw.rectangle((341, 98, 357, 131), fill=255)
    assert detector.update(sample, 0)[0] is None
    assert detector.update(sample.resize((810, 372)), .15)[0]["preset"] == "gun_semi"


def test_007_manual_override_then_model_abstention_and_load_failure(tmp_path, monkeypatch):
    from src.detection import dynamic
    import cv2
    pack = dynamic.Pack(tmp_path, "007firstlight.exe", bridge_profiles.game_folders()["007_first_light"])
    glyph = icon()
    monkeypatch.setattr(dynamic, "hud_icon", lambda image, hud: glyph)
    monkeypatch.setattr(dynamic, "shape_match", lambda *args: ({"preset": "fallback"}, .99))
    detector = dynamic.Detector(pack)
    monkeypatch.setattr(detector.model, "predict", lambda image: (None, .1))
    assert detector.match(glyph) == (None, .1)

    def missing(*args):
        raise cv2.error("missing model")

    monkeypatch.setattr(dynamic, "CnnModel", missing)
    assert dynamic.Detector(pack).match(glyph)[0]["preset"] == "fallback"
    pack.learn("Personal", "light_all", glyph)
    monkeypatch.undo()
    monkeypatch.setattr(dynamic, "hud_icon", lambda image, hud: glyph)
    assert dynamic.Detector(pack).match(glyph)[0]["preset"] == "light_all"


def test_bad_hud_does_not_break_refresh(tmp_path):
    from src.detection.dynamic import Pack
    source = tmp_path / "source.json"
    source.write_text('{"hud": {"shapes": [{}]}}')
    with pytest.raises(ValueError):
        Pack(tmp_path, "broken.exe", source)


def game_crop(filename, region):
    """Use a real screenshot cropped at the same bounds as the Windows capture."""
    from src.detection.dynamic import bounds
    root = Path(__file__).resolve().parents[1] / "training/games/007_first_light/cnn/screenshots"
    with Image.open(root / filename) as frame:
        x, y, w, h = bounds((0, 0, *frame.size), region)
        return frame.crop((x, y, x + w, y + h)).convert("RGB")


def test_007_replays_real_frames_and_releases_after_unknown(tmp_path):
    """Verify end-to-end template-free switching and the one-second timeout."""
    from src.detection.dynamic import Pack, Detector
    from src.detection.hud_cnn import CnnModel

    pack = Pack(tmp_path, "007firstlight.exe", bridge_profiles.game_folders()["007_first_light"])
    detector = Detector(pack)
    assert isinstance(detector.model, CnnModel)
    for t, filename, preset in [(0, "qd01-049.jpg", "gun_semi"),
                                (.4, "qd03-106.jpg", "gun_auto"),
                                (.8, "qd05-047.jpg", "gun_heavy")]:
        frame = game_crop(filename, pack.region)
        prior = detector.active
        assert detector.update(frame, t)[0] == prior
        assert detector.update(frame, t + .15)[0]["preset"] == preset
    unknown = game_crop("qd00-021.jpg", pack.region)
    assert detector.update(unknown, 1.1)[0]["preset"] == "gun_heavy"
    assert detector.update(unknown, 2.1)[0] is None


def test_first_light_legacy_brightness_rule_is_separate_from_cnn():
    from src.detection.dynamic import hud_icon

    pixels = np.zeros((100, 200, 3), dtype=np.uint8)
    pixels[20:35, 91:97] = 190
    pixels[20:24, 91:133] = 190
    image = Image.fromarray(pixels)
    assert hud_icon(image).size == (42, 15)
    dim = Image.fromarray(pixels // 2 + 40)
    assert hud_icon(dim) is None
    assert hud_icon(dim, {"classifier": "cnn"}).size == (42, 15)


def test_pre_cnn_profile_still_uses_its_legacy_classifier(tmp_path):
    """A profile without the CNN flag keeps the original descriptor and weights."""
    from src.detection.dynamic import Pack, Detector
    from src.detection.hud_model import HudModel

    archive = Path(__file__).resolve().parents[1] / "training/experiments/kernel_ridge/007_first_light"
    pack = Pack(tmp_path, "old.exe", archive / "profile.json")
    model = Detector(pack).model
    assert isinstance(model, HudModel)
    grid = np.array(list("899993013994000196000077"), dtype=float).reshape(4, 6)
    glyph = Image.fromarray((grid * (255 / 9)).astype("uint8"))
    item, _ = model.predict(glyph.resize((162, 120), Image.Resampling.NEAREST))
    assert item["preset"] == "gun_semi"
