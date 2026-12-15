"""Check menu visibility independently of the items available in the game."""

from dataclasses import replace
import json

import pytest
from PIL import Image, ImageDraw

from src.detection.dynamic import Pack
from src.games.bridge_profiles import read_profiles
from src.games.feedback import Feedback


HIGHLIGHT = "#fab532"
CONFIG = {
    "enabled": True,
    "region": [0.2, 0.1, 0.6, 0.8],
    "reference": "visuals/menu.png",
}


def wheel(slot=None, count=8, offset=0, size=240, color=HIGHLIGHT):
    """Draw a labeled test wheel. Slot zero is at the top, then clockwise."""
    image = Image.new("RGB", (240, 240), "#19392c")
    draw = ImageDraw.Draw(image)
    for i in range(count):
        angle = -90 + offset + i * 360 / count
        active = i in slot if isinstance(slot, list) else i == slot
        draw.pieslice((4, 4, 236, 236), angle - 180 / count + 1, angle + 180 / count - 1,
                      fill=color if active else "#20252a", outline="#e2e4ed", width=2)
    draw.ellipse((66, 66, 174, 174), fill="#141922", outline="white", width=2)
    return image.resize((size, size))


def radial_pack(tmp_path, config=CONFIG):
    source = tmp_path / "source" / "profile.json"
    (source.parent / "visuals").mkdir(parents=True, exist_ok=True)
    wheel(0).save(source.parent / "visuals/menu.png")
    source.write_text(json.dumps({"detection": {"radial": config}}))
    return Pack(tmp_path / "personal", "wheel.exe", source)


def test_radial_capture_is_per_game_and_opt_in(tmp_path):
    pack = radial_pack(tmp_path)
    assert not pack.can_switch and not pack.needs_capture and not pack.uses_icons
    assert not pack.enabled and not pack.feedback.controller
    pack.feedback.validate_presets(read_profiles()["_presets"])
    assert pack.feedback.radial.as_dict() == {**CONFIG, "open_threshold": .48}
    assert pack.visual(pack.feedback.radial.reference).size == (240, 240)
    pack.feedback = replace(pack.feedback, radial=replace(pack.feedback.radial, enabled=False))
    pack.save()
    restored = Pack(tmp_path / "personal", "wheel.exe", tmp_path / "source/profile.json")
    assert not restored.needs_capture and restored.defaults.radial.enabled
    assert restored.feedback.radial.configured and not restored.feedback.radial.enabled
    assert restored.visual(restored.feedback.radial.reference).size == (240, 240)


@pytest.mark.parametrize("change", [
    {"reference": "../bad.png"}, {"reference": "visuals/../../outside.png"},
    {"enabled": "true"}, {"region": [-.1, 0, 1, 1]}, {"reference": ""},
    {"open_threshold": .05}, {"open_threshold": float("inf")}, {"open_threshold": True},
])
def test_bad_radial_settings_are_rejected_before_switching(tmp_path, change):
    with pytest.raises(ValueError):
        radial_pack(tmp_path, {**CONFIG, **change}).feedback.validate_presets(read_profiles()["_presets"])


def test_personal_menu_crop_is_saved_only_on_commit_and_scoped_to_the_executable(tmp_path):
    pack = Pack(tmp_path, "wheel.exe")
    name = pack.add_visual(wheel(0))
    assert not (pack.folder / name).exists()
    assert pack.visual(name).size == (240, 240)
    pack.feedback = Feedback().override({"radial": {**CONFIG, "reference": name}})
    pack.enabled = True
    pack.save()
    assert (pack.folder / name).is_file()
    loaded = Pack(tmp_path, "wheel.exe")
    assert not loaded.enabled and loaded.feedback == pack.feedback
    with pytest.raises(OSError):
        Pack(tmp_path, "other.exe").visual(name)
    with pytest.raises(ValueError):
        loaded.visual("../outside.png")
    loaded.feedback = loaded.defaults
    loaded.save()
    assert not (pack.folder / name).exists()


def test_old_slot_assignments_cannot_supply_a_preset_or_break_a_working_profile(tmp_path):
    legacy = {**CONFIG, "slots": ["obsolete_preset", "racing"], "highlight": "#001122",
              "first_angle": 25, "require_match": False, "open_threshold": .6}
    pack = radial_pack(tmp_path, legacy)
    pack.feedback.validate_presets(read_profiles()["_presets"])
    assert pack.feedback.radial.as_dict() == {**CONFIG, "open_threshold": .6}
    assert not pack.can_switch


@pytest.mark.parametrize("count,offset", [(8, 0), (6, 30), (4, 45)])
def test_menu_ignores_highlights_and_needs_two_consecutive_closed_frames(tmp_path, count, offset):
    from src.detection.radial import RadialDetector

    pack = radial_pack(tmp_path)
    detector = RadialDetector(pack.feedback.radial, wheel(0, count, offset))
    closed = Image.new("RGB", (300, 300), HIGHLIGHT)
    assert not detector.update(closed).visible
    for highlight in (0, 1, None, [0, 2], 3):
        reading = detector.update(wheel(highlight, count, offset, size=300, color="#59ceec"))
        assert reading.visible and reading.similarity >= .48
    assert detector.update(closed).visible
    assert detector.update(wheel(1, count, offset)).visible
    assert detector.update(closed).visible
    assert not detector.update(closed).visible
    assert not detector.update(closed).visible


def test_preview_does_not_change_runtime_state_and_reset_forgets_the_menu(tmp_path):
    from src.detection.radial import RadialDetector

    config = radial_pack(tmp_path).feedback.radial
    detector = RadialDetector(config, wheel(0))
    assert detector.inspect(wheel(5)).visible and not detector.visible
    assert detector.update(wheel(2)).visible
    detector.reset()
    assert not detector.update(Image.new("RGB", (240, 240))).visible
    with pytest.raises(ValueError, match="outline"):
        RadialDetector(config, Image.new("RGB", (200, 200)))


@pytest.mark.parametrize("count,offset,diameter", [(4, 45, 196), (6, 30, 260), (8, 0, 318), (10, 12, 208), (12, 15, 224)])
def test_automatic_centered_wheels_need_no_reference_or_crop(count, offset, diameter):
    from src.detection.radial import RadialDetector

    config = Feedback.from_game({"detection": {"radial": {"enabled": True}}}).radial
    assert config.enabled and not config.reference and not config.region
    assert config.as_dict() == {"enabled": True}
    detector = RadialDetector(config)
    frame = Image.new("RGB", (360, 360), "#528271")
    start = (frame.width - diameter) // 2
    for highlight in (0, 2, None):
        frame.paste(wheel(highlight, count, offset, diameter, color="#81165c"), (start, start))
        assert detector.update(frame).visible
    assert detector.update(Image.new("RGB", (360, 360))).visible
    assert not detector.update(Image.new("RGB", (360, 360))).visible


def test_a_circle_a_cross_and_a_busy_scene_do_not_hide_the_held_item():
    from src.detection.radial import RadialDetector
    from test_equipment import prop

    detector = RadialDetector(Feedback().override({"radial": {"enabled": True}}).radial)
    target = Image.new("RGB", (240, 240), "#141922")
    drawing = ImageDraw.Draw(target)
    for r in (38, 63, 105):
        drawing.ellipse((120 - r, 120 - r, 120 + r, 120 + r), outline="white", width=2)
    assert not detector.inspect(target).visible
    drawing.line((0, 120, 239, 120), fill="white", width=2)
    drawing.line((120, 0, 120, 239), fill="white", width=2)
    assert not detector.inspect(target).visible
    assert not detector.inspect(prop(23)).visible


@pytest.mark.parametrize("filename", [
    "extraigx04-023.jpg", "qd03-051.jpg", "qd08a-041.jpg", "qd09-007.jpg", "qd10-069.jpg", "rkp1-010.jpg",
])
def test_busy_gameplay_does_not_count_as_a_selection_wheel(filename):
    from pathlib import Path
    from src.detection.radial import RadialDetector

    screenshots = Path(__file__).resolve().parents[1] / "training/007_first_light/cnn/screenshots"
    detector = RadialDetector(Feedback().override({"radial": {"enabled": True}}).radial)
    with Image.open(screenshots / filename) as frame:
        side = min(frame.size)
        x, y = (frame.width - side) // 2, (frame.height - side) // 2
        assert not detector.inspect(frame.crop((x, y, x + side, y + side))).visible
