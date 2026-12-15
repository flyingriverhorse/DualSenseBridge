"""Replay complete multi-source sessions through the same manager as the Windows app."""

from dataclasses import replace

from PIL import Image, ImageDraw

from src.detection import hud_capture
from src.detection.dynamic import Pack
from test_equipment import AREA, prop
from test_radial import CONFIG, wheel


CLOSED = Image.new("RGB", (240, 240), "#15191c")
HUD = [0, 0, .25, .2]


def scenario(tmp_path, *, with_view=False, with_hud=False):
    """Build a local game with no default static profile or mapped buttons."""
    pack = Pack(tmp_path, "wheel.exe")
    options = {"radial": {**CONFIG, "reference": pack.add_visual(wheel(0))}}
    if with_view:
        options["equipment"] = {"enabled": True, "region": AREA, "samples": [
            {"name": "Scanner", "preset": "investigate", "image": pack.add_visual(prop(11))},
            {"name": "Gloves", "preset": "melee_hits", "image": pack.add_visual(prop(22))},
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


def test_same_wheel_position_follows_the_actual_held_item_and_cancel_keeps_it(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, with_view=True))
    scanner = {"name": "Scanner", "preset": "investigate"}
    gloves = {"name": "Gloves", "preset": "melee_hits"}

    def observe(now, menu, held):
        replay.menu(menu)
        replay.frames[tuple(AREA)] = held
        monitor.sample(None, now)
        return monitor.manager.output()

    assert observe(0, CLOSED, prop(11)).item is None
    assert observe(.1, CLOSED, prop(11)).item == scanner
    replay.calls.clear()
    for i, frame in enumerate([wheel(0), wheel(1), wheel(1), CLOSED]):
        result = observe(1 + .1 * i, frame, prop(22))
        assert result.item == scanner and result.suspend_buttons
    assert set(replay.calls) == {tuple(CONFIG["region"])}
    # The equip animation can hide both items. A single clear frame is still insufficient.
    assert observe(1.4, CLOSED, CLOSED).item == scanner
    assert observe(1.6, CLOSED, prop(22)).item == scanner
    result = observe(1.7, CLOSED, prop(22))
    assert result.item == gloves and not result.suspend_buttons and "Gloves" in result.status
    # Cancel after hovering over something else. The character still has the gloves.
    for i, frame in enumerate([wheel(4), wheel(4), CLOSED, CLOSED, CLOSED]):
        assert observe(2 + .1 * i, frame, prop(22)).item == gloves
    # The same position as before can now lead to a different item.
    for i, frame in enumerate([wheel(1), wheel(1), CLOSED, CLOSED]):
        assert observe(3 + .1 * i, frame, prop(11)).item == gloves
    assert observe(3.4, CLOSED, prop(11)).item == scanner
    assert observe(4.5, CLOSED, CLOSED).item is None


def test_hud_alone_recognizes_the_equipped_item_only_after_the_wheel_closes(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, with_hud=True))
    replay.frames[tuple(HUD)] = glyph()
    # Discard the one partial match from before opening. Never use an icon shown inside the wheel.
    for i, frame in enumerate([CLOSED, wheel(3), wheel(5), CLOSED, CLOSED]):
        replay.menu(frame)
        monitor.sample(None, i * .1)
        assert monitor.manager.output().item is None
    assert replay.calls.count(tuple(HUD)) == 2
    monitor.sample(None, .5)
    item = monitor.manager.output().item
    assert item["name"] == "Icon" and item["preset"] == "bow"
    assert "Slot" not in monitor.manager.last_match


def test_unrecognized_item_after_closure_has_a_bounded_grace_period_and_focus_loss_clears_it(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, with_view=True))
    replay.frames[tuple(AREA)] = prop(11)
    for t in (0, .1):
        monitor.sample(None, t)
    replay.frames[tuple(AREA)] = CLOSED
    for t, frame in ((.5, wheel(0)), (4, wheel(0)), (4.1, CLOSED), (4.2, CLOSED), (4.8, CLOSED)):
        replay.menu(frame)
        monitor.sample(None, t)
        assert monitor.manager.output().item["preset"] == "investigate"
    monitor.sample(None, 5.3)
    assert monitor.manager.output().item is None
    replay.frames[tuple(AREA)] = prop(22)
    for t in (6, 6.1):
        monitor.sample(None, t)
    assert monitor.manager.output().item["preset"] == "melee_hits"
    replay.menu(wheel(5))
    monitor.sample(None, 7)
    monitor.pause()
    assert monitor.manager.output().item is None and not monitor.manager.output().suspend_buttons
    monitor.resume(False)
    replay.menu(CLOSED)
    monitor.sample(None, 8)
    assert monitor.manager.output().item is None


def test_held_item_after_selection_wins_over_outdated_hud(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    monitor = hud_capture.Monitor(scenario(tmp_path, with_view=True, with_hud=True))
    replay.frames[tuple(HUD)] = glyph()
    for t in (0, .1):
        monitor.sample(None, t)
    assert monitor.manager.output().item["name"] == "Icon"
    replay.frames[tuple(AREA)] = prop(22)
    for i, frame in enumerate([wheel(2), wheel(4), CLOSED, CLOSED, CLOSED]):
        replay.menu(frame)
        monitor.sample(None, 1 + .1 * i)
    assert monitor.manager.output().item == {"name": "Gloves", "preset": "melee_hits"}
    replay.frames[tuple(AREA)] = CLOSED
    monitor.sample(None, 2.5)
    assert monitor.manager.output().item["name"] == "Icon"


def test_without_wheel_hud_beats_equipment_and_frames_are_shared_when_regions_match(tmp_path, monkeypatch):
    replay = Replay()
    monkeypatch.setattr(hud_capture, "grab_game", replay.grab)
    pack = scenario(tmp_path, with_view=True, with_hud=True)
    pack.feedback = pack.feedback.override({"radial": {"enabled": False}})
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
    assert not output.suspend_buttons
    errors.clear()
    replay.menu(CLOSED)
    replay.frames[tuple(HUD)] = glyph()
    replay.frames[tuple(AREA)] = CLOSED
    for t in (.6, 1.5):
        monitor.sample(None, t)
    output = monitor.manager.output()
    assert output.item["preset"] == "bow" and "Black frame" not in output.status


def test_wheel_alone_never_selects_an_item_or_starts_capture(tmp_path):
    pack = scenario(tmp_path)
    assert not pack.needs_capture and not pack.can_switch
    monitor = hud_capture.Monitor(pack)
    assert not monitor.manager.available
    assert not monitor.manager.wheel and monitor.manager.output().item is None
    assert "HUD" in monitor.manager.output().status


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


def test_game_profile_can_run_both_sources_without_player_calibration(tmp_path):
    import json
    from src.detection.manager import DetectionManager

    game = tmp_path / "package"
    (game / "visuals").mkdir(parents=True)
    prop(22).save(game / "visuals/gloves.png")
    profile = {"_exe": ["wheel.exe"], "detection": {
        "radial": {"enabled": True},
        "equipment": {"region": AREA, "samples": [
            {"name": "Gloves", "preset": "melee_hits", "image": "visuals/gloves.png"}
        ]},
    }}
    source = game / "profile.json"
    source.write_text(json.dumps(profile))
    pack = Pack(tmp_path / "personal", "wheel.exe", source)
    assert not pack.path.exists() and not pack.enabled
    assert pack.feedback.equipment.enabled and pack.feedback.radial.enabled
    manager = DetectionManager(pack)
    assert manager.available and manager.wheel and not manager.warnings
    menus = iter([wheel(0), wheel(3), CLOSED, CLOSED, CLOSED])
    viewed = []

    def grab(region=None, *, center=False):
        if center:
            return next(menus)
        assert tuple(region) == tuple(AREA)
        viewed.append(region)
        return prop(22)

    for i in range(5):
        manager.process(grab, i * .1)
        if i < 4:
            assert manager.output().item is None
    assert len(viewed) == 2 and manager.output().item["preset"] == "melee_hits"
    assert not pack.path.exists() and not pack.pending_visuals
