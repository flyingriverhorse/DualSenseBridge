"""Exercise visual selection from menu frames, without any keyboard or controller input."""

from dataclasses import replace
import json

import pytest
from PIL import Image, ImageDraw

from src.detection.dynamic import Pack
from src.games.bridge_profiles import read_profiles
from src.games.feedback import Feedback


HIGHLIGHT = "#fab532"
SLOTS = ["light_all", "charge_hold", None, "bow", "off", "investigate", "racing", "light_all"]
CONFIG = {
    "enabled": True,
    "region": [0.2, 0.1, 0.6, 0.8],
    "reference": "visuals/menu.png",
    "highlight": HIGHLIGHT,
    "slots": SLOTS,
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
    assert pack.can_switch and pack.needs_capture and not pack.uses_icons
    assert not pack.enabled and not pack.feedback.controller
    pack.feedback.validate_presets(read_profiles()["_presets"])
    assert pack.feedback.radial.slots == tuple(SLOTS)
    assert pack.visual(pack.feedback.radial.reference).size == (240, 240)
    pack.feedback = replace(pack.feedback, radial=replace(pack.feedback.radial, enabled=False))
    pack.save()
    restored = Pack(tmp_path / "personal", "wheel.exe", tmp_path / "source/profile.json")
    assert not restored.needs_capture and restored.defaults.radial.enabled
    assert restored.feedback.radial.slots == tuple(SLOTS)
    assert restored.visual(restored.feedback.radial.reference).size == (240, 240)


@pytest.mark.parametrize("change", [
    {"reference": "../bad.png"}, {"reference": "visuals/../../outside.png"},
    {"enabled": "true"}, {"slots": []}, {"slots": ["racing"]}, {"slots": [None] * 6},
    {"slots": [3, "off"]}, {"slots": ["off", "unknown"]}, {"highlight": "yellow"},
    {"region": [-.1, 0, 1, 1]}, {"first_angle": float("inf")}, {"require_match": 1},
    {"inner_radius": .8, "outer_radius": .4}, {"min_fill": 0}, {"tolerance": 300},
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
    assert loaded.enabled and loaded.feedback == pack.feedback
    with pytest.raises(OSError):
        Pack(tmp_path, "other.exe").visual(name)
    with pytest.raises(ValueError):
        loaded.visual("../outside.png")
    loaded.feedback = loaded.defaults
    loaded.save()
    assert not (pack.folder / name).exists()


def test_wheel_commits_the_last_stable_slot_only_after_closing(tmp_path):
    from src.detection.radial import RadialDetector

    pack = radial_pack(tmp_path)
    detector = RadialDetector(pack.feedback.radial, pack.visual("visuals/menu.png"))
    closed = Image.new("RGB", (300, 300), HIGHLIGHT)
    assert not detector.update(closed).visible
    for i in (0, 0, 3, 5, 5):
        reading = detector.update(wheel(i, size=300))
        assert reading.visible and reading.hover == i and reading.selected is None
    assert detector.update(closed).selected is None
    event = detector.update(closed)
    assert event.selected == 5 and not event.visible
    assert detector.update(closed).selected is None


@pytest.mark.parametrize("slots", [[0], [1, 1, None], [5, 5, 4], [2, 2], [[0, 4], [0, 4]]])
def test_unstable_cancelled_unassigned_and_ambiguous_menus_never_commit(tmp_path, slots):
    from src.detection.radial import RadialDetector

    pack = radial_pack(tmp_path)
    detector = RadialDetector(pack.feedback.radial, wheel(0))
    for slot in slots:
        assert detector.update(wheel(slot)).visible
    closed = Image.new("RGB", (240, 240))
    assert detector.update(closed).selected is None
    result = detector.update(closed)
    assert result.cancelled and result.selected is None


def test_rotated_six_slot_menu_resets_on_focus_loss(tmp_path):
    from src.detection.radial import RadialDetector

    pack = radial_pack(tmp_path, dict(CONFIG, slots=SLOTS[:6], first_angle=30))
    frame = wheel(3, count=6, offset=30)
    detector = RadialDetector(pack.feedback.radial, frame)
    assert detector.update(frame).hover == 3
    assert detector.update(frame).hover == 3
    detector.reset()
    for _ in range(3):
        assert detector.update(Image.new("RGB", (240, 240))).selected is None
    with pytest.raises(ValueError, match="wheel"):
        RadialDetector(pack.feedback.radial, Image.new("RGB", (200, 200)))
