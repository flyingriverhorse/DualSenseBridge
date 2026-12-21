"""Rebind real shortcut icons on a synthetic HUD without a running game."""

from dataclasses import replace
import json

from PIL import Image, ImageDraw
import pytest

from src.detection.dynamic import Pack, bounds
from src.detection.manager import DetectionManager
from src.games.bridge_profiles import game_folders, read_profiles
from src.games.vision import ShortcutHUD


PROFILE = game_folders()["resident_evil_requiem"]
SLOTS = {
    "Up": ((383, 200), (384, 120), (384, 42)),
    "Down": ((383, 232), (384, 312), (384, 390)),
    "Left": ((367, 216), (258, 216), (110, 216)),
    "Right": ((399, 216), (510, 216), (658, 216)),
}


@pytest.fixture
def pack(tmp_path):
    return Pack(tmp_path, "re9.exe", PROFILE)


def overlay(pack, filename, direction="Down", slot=1):
    """Draw only the controls. Icon names and labels contain no position information."""
    image = Image.new("RGB", (768, 432), "#252525")
    draw = ImageDraw.Draw(image)
    (px, py), *centers = SLOTS[direction]
    draw.rectangle((px-6, py-6, px+6, py+6), fill="#686868")
    x, y = centers[slot-1]
    draw.rectangle((x-69, y-34, x+69, y+34), outline="#b0b0b0", width=2, fill="#575757")
    if filename:
        image.paste(pack.visual(f"visuals/{filename}.png"), (x-64, y-29))
    return image


def test_shortcuts_use_their_own_source_and_persist_only_the_switch(pack):
    profile = read_profiles()["resident_evil_requiem"]
    assert profile["_auto_detect"] and pack.exe in profile["_exe"]
    assert pack.needs_capture and pack.can_switch and not pack.feedback.radial.enabled
    settings = pack.feedback.shortcuts
    assert ShortcutHUD().override(settings.as_dict()) == settings
    pack.feedback.validate_presets(read_profiles()["_presets"])
    pack.feedback = replace(pack.feedback, shortcuts=replace(settings, enabled=False))
    pack.save()
    assert json.loads(pack.path.read_text())["detection"]["shortcuts"] == {"enabled": False}
    loaded = Pack(pack.folder.parent, pack.exe, PROFILE)
    assert loaded.uses_icons and loaded.can_switch
    assert not loaded.feedback.shortcuts.enabled
    assert loaded.feedback.shortcuts.samples == settings.samples


@pytest.mark.parametrize("direction", SLOTS)
@pytest.mark.parametrize("slot", [1, 2])
def test_every_weapon_can_move_to_either_slot_on_any_arm(pack, direction, slot):
    manager = DetectionManager(pack)
    assert manager.available and not manager.warnings and manager.wheel is None
    for sample in pack.feedback.shortcuts.samples:
        filename = sample.image.split("/")[1].removesuffix(".png")
        image = overlay(pack, filename, direction, slot)
        reading = manager.shortcuts.inspect(image)
        assert reading.position == f"{direction} {slot}"
        assert reading.choice.item() == sample.item()


def test_live_changes_survive_closure_but_not_unknown_items_or_focus_loss(pack):
    pack.feedback = replace(pack.feedback, hud=False)
    manager = DetectionManager(pack)
    closed = Image.new("RGB", (768, 432))

    def step(frame):
        def capture(region):
            assert bounds((0, 0, 1920, 1080), region) == (1096, 424, 768, 432)
            return frame

        manager.process(capture, 0)
        result = manager.output()
        assert not result.suspend_buttons and result.wheel_selection is None
        return result.item and result.item["preset"]

    first = overlay(pack, "shotgun")
    second = overlay(pack, "gal", slot=2)
    assert step(first) is None
    assert step(first) == "gun_heavy"
    assert step(second) == "gun_heavy"
    assert step(second) == "gun_auto"
    for _ in range(20):
        assert step(closed) == "gun_auto"
    moved = overlay(pack, "shotgun", slot=2)
    assert step(moved) == "gun_auto"
    assert step(moved) == "gun_heavy"
    unknown = overlay(pack, None, "Left")
    assert step(unknown) == "gun_heavy"
    assert step(unknown) is None
    assert step(first) is None
    manager.reset()
    assert step(first) is None
    assert step(first) == "gun_heavy"
    # A failed crop interrupts confirmation. Focus loss separately resets the manager.
    assert step(None) == "gun_heavy"
    assert step(second) == "gun_heavy"
    manager.reset()
    assert step(first) is None


def test_white_scenery_ambiguous_frames_and_changed_ammo(pack):
    detector = DetectionManager(pack).shortcuts
    frame = overlay(pack, "gal")
    draw = ImageDraw.Draw(frame)
    draw.rectangle((380, 324, 440, 337), fill="white")
    assert detector.inspect(frame.resize((512, 288))).choice.name == "Gal"
    draw.rectangle((315, 356, 453, 424), outline="#b0b0b0", width=2, fill="#575757")
    assert detector.inspect(frame) is None
    frame = overlay(pack, "gal")
    ImageDraw.Draw(frame).rectangle((360, 194, 406, 240), fill="#252525")
    assert detector.inspect(frame) is None
    assert detector.inspect(Image.new("RGB", (768, 432), "white")) is None


def test_invalid_or_missing_shortcut_examples_fail_safely(pack):
    with pytest.raises(ValueError):
        pack.feedback.shortcuts.override({"layout": "unregistered"})
    with pytest.raises(ValueError):
        pack.feedback.shortcuts.override({"samples": []})
    pack.pending_visuals["visuals/shotgun.png"] = Image.new("RGB", (100, 100))
    manager = DetectionManager(pack)
    assert manager.available and not manager.shortcuts and "Shortcut HUD unavailable" in manager.warnings


def equipped(name):
    folder = PROFILE.parents[2] / "training/resident_evil_requiem/hud/checks"
    with Image.open(folder / f"{name}.png") as image:
        return image.convert("RGB")


def test_shortcuts_win_during_swap_then_equipped_icon_can_correct_them(pack):
    manager = DetectionManager(pack)
    closed = Image.new("RGB", (768, 432))

    def step(now, shortcut, name):
        manager.process(lambda region: shortcut if region == pack.feedback.shortcuts.region
                        else equipped(name), now)
        item = manager.output().item
        return item and item["name"]

    assert step(0, closed, "handgun") is None
    assert step(.08, closed, "handgun") == "Alligator Snapper"
    first = overlay(pack, "shotgun", "Right")
    assert step(.16, first, "handgun") == "Alligator Snapper"
    assert step(.24, first, "handgun") == "MSBG 500"
    # Repeated old HUD frames cannot undo the immediately applied shortcut.
    for now in (.32, .40, .52, .64, .72):
        assert step(now, first, "handgun") == "MSBG 500"
    assert step(.95, first, "shotgun") == "MSBG 500"
    assert step(1.05, first, "shotgun") == "MSBG 500"
    # A missed or cancelled shortcut can be corrected while the overlay stays visible.
    assert step(1.15, first, "gal") == "MSBG 500"
    assert step(1.25, first, "gal") == "MSBG 500"
    assert step(1.55, first, "gal") == "MSBG 500"
    assert step(1.75, first, "gal") == "Gal"
    for now in (1.85, 3., 60.):
        assert step(now, closed, "hidden") == "Gal"
    manager.reset()
    assert step(61., closed, "hidden") is None


def test_unknown_shortcut_does_not_restore_stale_equipped_icon(pack):
    manager = DetectionManager(pack)
    closed = Image.new("RGB", (768, 432))
    unknown = overlay(pack, None, "Left")

    def step(now, shortcut, icon):
        manager.process(lambda region: shortcut if region == pack.feedback.shortcuts.region
                        else equipped(icon), now)
        return manager.output().item

    assert step(0, closed, "handgun") is None
    assert step(.08, closed, "handgun")["name"] == "Alligator Snapper"
    step(.16, unknown, "handgun")
    assert step(.24, unknown, "handgun") is None
    for now in (.92, 1., 1.24):
        assert step(now, closed, "handgun") is None
    assert step(1.32, closed, "hidden") is None
    assert step(1.40, closed, "gal") is None
    assert step(1.48, closed, "gal") is None
    assert step(2., closed, "gal")["name"] == "Gal"


def test_equipped_icon_works_independently_of_shortcuts(pack):
    pack.feedback = replace(pack.feedback, shortcuts=replace(pack.feedback.shortcuts, enabled=False))
    manager = DetectionManager(pack)
    assert manager.shortcuts is None
    for i, (name, preset) in enumerate([("shotgun", "gun_heavy"), ("gal", "gun_auto")]):
        for offset in (0., .08, .3, .6):
            manager.process(lambda region: equipped(name), 2 * i + offset)
        manager.process(lambda region: equipped("hidden"), 2 * i + 1.5)
        assert manager.output().item["preset"] == preset


def test_grace_icons_and_a_dim_frame_do_not_clear_the_held_item(pack):
    manager = DetectionManager(pack)
    for name, expected in (("freya", "Freya's Needle"), ("ss_m232", "S&S M232")):
        manager.reset()
        for i, frame in enumerate([name, name, "b934", "hidden"]):
            manager.observe(equipped(frame), i * .12)
        manager.observe(equipped("hidden"), 6)
        assert manager.output().item["name"] == expected


def test_conflicting_icon_must_stay_visible(pack):
    manager = DetectionManager(pack)
    for seconds, name in [(0, "shotgun"), (.1, "shotgun"), (.3, "gal"), (.4, "gal"),
                          (.5, "gal"), (.6, "hidden"), (1.1, "gal"), (1.2, "gal")]:
        manager.observe(equipped(name), seconds)
    assert manager.output().item["name"] == "MSBG 500"
