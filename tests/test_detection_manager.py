"""Replay complete multi-source sessions through the same manager as the Windows app."""

from dataclasses import replace

from PIL import Image, ImageDraw

from src.detection import hud_capture
from src.detection.dynamic import Pack
from test_equipment import AREA, prop
from test_radial import CONFIG, wheel


CLOSED = Image.new("RGB", (240, 240), "#15191c")
HUD = [0, 0, .25, .2]


def scenario(tmp_path, *, verify=False, with_view=False, with_hud=False):
    """Build a local game with no default static profile or mapped buttons."""
    pack = Pack(tmp_path, "wheel.exe")
    options = {"radial": {**CONFIG, "require_match": verify, "reference": pack.add_visual(wheel(0))}}
    if with_view:
        options["equipment"] = {"enabled": True, "region": AREA, "samples": [
            {"name": "Scanner", "preset": "investigate", "image": pack.add_visual(prop(11))},
            {"name": "Lantern", "preset": "light_all", "image": pack.add_visual(prop(22))},
        ]}
    if with_hud:
        pack.region = HUD
        pack.learn("Icon", "bow", glyph())
    pack.feedback = pack.feedback.override(options)
    pack.enabled = True
    pack.save()
    return Pack(tmp_path, pack.exe)


def glyph():
    frame = Image.new("RGB", (80, 60))
    ImageDraw.Draw(frame).ellipse((20, 10, 64, 47), fill="white")
    return frame


class Replay:
    """Supply game crops rather than screenshots, including missing focus and blank regions."""

    def __init__(self):
        self.frames = {tuple(CONFIG["region"]): CLOSED, tuple(AREA): CLOSED, tuple(HUD): CLOSED}
        self.calls = []

    def grab(self, screen, exe, region=None, *, center=False):
        assert exe == "wheel.exe" and not center
        self.calls.append(tuple(region))
        return self.frames[tuple(region)]

    def menu(self, frame):
        self.frames[tuple(CONFIG["region"])] = frame


def test_menu_hover_does_not_change_the_effect_and_cancel_preserves_selection(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path))
    assert monitor.manager.available
    assert not monitor.manager.detector and not monitor.manager.equipment

    def observe(frame, now):
        replay.menu(frame)
        monitor.sample(None, now)
        return monitor.manager.output().item

    for now, frame in enumerate([wheel(0), wheel(0), wheel(1), wheel(1), CLOSED]):
        assert observe(frame, now / 10) is None
    assert observe(CLOSED, .5)["preset"] == "charge_hold"
    assert observe(CLOSED, 4)["preset"] == "charge_hold"
    for now, frame in enumerate([wheel(5), wheel(5), wheel(None), CLOSED, CLOSED]):
        assert observe(frame, 5 + now / 10)["preset"] == "charge_hold"
    assert set(replay.calls) == {tuple(CONFIG["region"])}
    assert observe(None, 6) is None
    assert observe(CLOSED, 7) is None


def test_wait_for_fresh_first_person_confirmation_after_closing(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, verify=True, with_view=True))
    for i, frame in enumerate([wheel(5), wheel(5), CLOSED, CLOSED]):
        replay.menu(frame)
        monitor.sample(None, i * .2)
        assert monitor.manager.output().item is None
    assert "confirm" in monitor.manager.output().status.lower()
    assert tuple(AREA) not in replay.calls
    replay.frames[tuple(AREA)] = prop(11)
    monitor.sample(None, 1)
    assert monitor.manager.output().item is None
    monitor.sample(None, 1.3)
    assert monitor.manager.output().item["preset"] == "investigate"
    replay.frames[tuple(AREA)] = CLOSED
    monitor.sample(None, 4)
    assert monitor.manager.output().item["preset"] == "investigate"
    for i, frame in enumerate([wheel(1), wheel(1), CLOSED, CLOSED, CLOSED]):
        replay.menu(frame)
        monitor.sample(None, 5 + .2 * i)
        assert monitor.manager.output().item["preset"] == "investigate"
    monitor.sample(None, 9)
    assert monitor.manager.output().item["preset"] == "investigate"
    replay.frames[tuple(AREA)] = prop(22)
    monitor.sample(None, 10)
    monitor.sample(None, 10.3)
    assert monitor.manager.output().item["preset"] == "light_all"
    monitor.sample(None, 11)
    monitor.pause()
    assert monitor.manager.output().item is None


def test_hud_beats_equipment_and_frames_are_shared_when_regions_match(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    pack = scenario(tmp_path, with_view=True, with_hud=True)
    monitor = hud_capture.Monitor(pack)
    replay.frames[tuple(AREA)] = prop(11)
    replay.frames[tuple(HUD)] = glyph()
    for t in (0, .3):
        monitor.sample(None, t)
    assert monitor.manager.output().item["preset"] == "bow"
    replay.frames[tuple(HUD)] = CLOSED
    monitor.sample(None, 1.5)
    assert monitor.manager.output().item["preset"] == "investigate"
    pack.feedback = replace(pack.feedback, equipment=replace(pack.feedback.equipment, region=tuple(HUD)))
    replay.calls.clear()
    hud_capture.Monitor(pack).sample(None, 0)
    assert replay.calls.count(tuple(HUD)) == 1


def test_missing_wheel_never_takes_down_equipment_or_reads_the_menu(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    pack = scenario(tmp_path, with_view=True)
    (pack.folder / pack.feedback.radial.reference).unlink()
    replay.frames[tuple(AREA)] = prop(11)
    monitor = hud_capture.Monitor(pack)
    for t in (0, .3):
        monitor.sample(None, t)
    assert monitor.manager.output().item["preset"] == "investigate"
    assert "Radial menu unavailable" in monitor.manager.output().status
    assert set(replay.calls) == {tuple(AREA)}


def test_driving_can_enter_from_vision_alone_and_takes_priority(tmp_path, monkeypatch):
    pack = Pack(tmp_path, "wheel.exe")
    pack.feedback = pack.feedback.override({"driving": {"enabled": True, "require_pedal": False}})
    assert not pack.feedback.drive_requires_pedal
    from src.detection import manager

    calls = []

    def grab(screen, exe, region=None, *, center=False):
        assert center and region is None
        calls.append(exe)
        return CLOSED

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    monkeypatch.setattr(manager.CarDetector, "score", lambda *args: .8)
    monitor = hud_capture.Monitor(pack)
    monitor.sample(None, 0)
    monitor.sample(None, .4)
    assert monitor.manager.output().item["preset"] == "racing"
    assert monitor.manager.output().suspend_buttons and len(calls) == 2


def test_a_failed_crop_never_closes_a_menu_or_interrupts_healthy_sources(tmp_path, monkeypatch):
    replay = Replay()
    errors = set()

    def grab(*args, **kwargs):
        if tuple(args[2]) in errors:
            raise ValueError("Black frame. Try borderless windowed mode.")
        return replay.grab(*args, **kwargs)

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, with_view=True, with_hud=True))
    replay.menu(wheel(1))
    monitor.sample(None, 0)
    monitor.sample(None, .1)
    errors.update({tuple(CONFIG["region"]), tuple(HUD)})
    replay.frames[tuple(AREA)] = prop(11)
    for t in (.2, .4):
        monitor.sample(None, t)
    output = monitor.manager.output()
    assert output.item["preset"] == "investigate" and "Black frame" in output.status
    assert not output.suspend_buttons and not monitor.manager.selected
    errors.clear()
    replay.menu(CLOSED)
    replay.frames[tuple(HUD)] = glyph()
    for t in (.6, .9):
        monitor.sample(None, t)
    output = monitor.manager.output()
    assert output.item["preset"] == "bow" and "Black frame" not in output.status


def test_strict_wheel_with_no_confirmation_source_does_not_watch_screen(tmp_path):
    pack = scenario(tmp_path, verify=True)
    monitor = hud_capture.Monitor(pack)
    assert not monitor.manager.available
    assert "confirmation" in monitor.manager.output().status.lower()


def test_a_lost_custom_template_does_not_disable_other_icons(tmp_path, monkeypatch):
    pack = scenario(tmp_path, with_hud=True)
    pack.items.append({"name": "Broken", "icon": "icons/missing.png", "preset": "off"})
    replay = Replay()
    replay.frames[tuple(HUD)] = glyph()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(pack)
    for t in (0., .3):
        monitor.sample(None, t)
    assert monitor.manager.output().item["preset"] == "bow"
    assert "unavailable" in monitor.manager.output().status
