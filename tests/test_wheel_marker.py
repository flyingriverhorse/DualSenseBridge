"""Replay RDR2's tab and outside cursor using the same profile as the desktop."""

import csv
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageEnhance

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from src.games.red_dead_redemption_2 import DIRECTIONS, WheelReader
from src.games.bridge_profiles import game_folders
from src.games.vision import RadialMenu


ROOT = Path(__file__).resolve().parents[1] / "training/games/red_dead_redemption_2/cnn"


@pytest.fixture
def pack(tmp_path):
    return Pack(tmp_path, "rdr2.exe", game_folders()["red_dead_redemption_2"])


def square(name):
    """Recreate one centered capture regardless of the desktop aspect ratio."""
    with Image.open(ROOT / "screenshots" / name) as image:
        side = min(image.size)
        x, y = (image.width - side) // 2, (image.height - side) // 2
        return image.crop((x, y, x + side, y + side)).convert("RGB")


def test_reviewed_rdr2_tabs_and_outer_cursor(pack):
    manager = DetectionManager(pack)
    assert manager.available and pack.needs_capture and not pack.enabled
    assert pack.visual_model("menu.onnx", "menu.onnx").read_bytes() == (ROOT / "models/menu.onnx").read_bytes()
    with (ROOT / "csv/wheel_tabs.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert sum(bool(row["selected_direction"]) for row in rows) == 22
    for row in rows:
        assert bool(row["selected_direction"]) == (row["tab"] == "weapons")
        frame = square(row["file"])
        reading = manager.wheel.inspect(frame)
        assert reading.visible, row["file"]
        assert reading.highlight == (row["selected_direction"] or None), row["file"]
        assert reading.preset == (row["preset"] or None), row["file"]
        assert not manager.wheel.visible
        dim = ImageEnhance.Brightness(frame).enhance(.72)
        for variant in (dim, frame.resize((1080, 1080))):
            replay = manager.wheel.inspect(variant)
            assert replay.highlight == reading.highlight, row["file"]
            assert replay.preset == reading.preset, row["file"]


def red_arc(image):
    return WheelReader(RadialMenu(), None).read(image)[0]


def simulated_marker(*angles, first_tab=True, border=False):
    """Draw only the tab prompt and a rim. No item pixels are needed."""
    frame = Image.new("RGB", (432, 432), "#646464")
    draw = ImageDraw.Draw(frame)
    draw.rectangle((166, 60, 266, 87), fill="#151515")
    draw.rectangle((210, 65, 222, 73), fill="white")
    if border:
        draw.line((0, 65, 431, 65), fill="yellow", width=2)
    colors = ("white", "#666666") if first_tab else ("#666666", "white")
    draw.rectangle((183, 77, 212, 83), fill=colors[0])
    draw.rectangle((220, 77, 249, 83), fill=colors[1])
    draw.ellipse((77, 97, 355, 375), fill="#242424")
    # Red in the central panel and a corner should not count as a selection.
    draw.rectangle((196, 209, 240, 260), fill="red")
    draw.rectangle((5, 6, 40, 35), fill="red")
    for angle in angles:
        draw.arc((77, 97, 355, 375), angle - 19, angle + 19, fill="red", width=7)
    return frame


@pytest.mark.parametrize("index", range(8))
def test_all_directions_work_with_a_thin_horizontal_overlay(index):
    assert red_arc(simulated_marker(index * 45 - 90, border=True)) == DIRECTIONS[index]


def test_unmarked_inactive_or_competing_directions_are_ignored():
    assert red_arc(simulated_marker()) is None
    assert red_arc(simulated_marker(180, first_tab=False)) is None
    assert red_arc(simulated_marker(45, 180)) is None


def test_final_highlight_needs_stability_and_two_closed_frames(pack):
    manager = DetectionManager(pack)
    left = square("rmenu04-001.jpg")
    top = square("wheel-l018.jpg")
    closed = Image.new("RGB", (432, 432), "#666666")
    grabs = []

    def step(frame, i):
        def capture(*, center):
            grabs.append(center)
            return frame

        manager.process(capture, i * .08)
        return manager.output()

    for i, frame in enumerate((left, left, top, top, closed)):
        decision = step(frame, i)
        assert decision.suspend_buttons
        assert decision.item is None and decision.wheel_selection is None
    decision = step(closed, 5)
    assert decision.wheel_selection == "top" and "top" in decision.status
    assert not decision.suspend_buttons and decision.item["preset"] == "gun_old"
    assert grabs == [True] * 6
    assert step(closed, 6).wheel_selection == "top"
    assert step(left, 7).wheel_selection is None


def test_dual_wield_arrows_are_a_mode_not_an_item(pack):
    manager = DetectionManager(pack)
    closed = square("ppr003-005.jpg")
    top = square("wheel-l018.jpg")
    arrows = square("wheel-l022.jpg")
    for frame in (top, top, closed, closed):
        manager.process(lambda **kwargs: frame, 0)
    assert manager.output().item["preset"] == "gun_old"
    for frame in (arrows, arrows, closed, closed):
        manager.process(lambda **kwargs: frame, 0)
    result = manager.output()
    assert result.wheel_selection == "top"
    assert result.item is None


def test_same_direction_requires_two_votes_for_the_final_icon(pack):
    manager = DetectionManager(pack)
    first = square("wheel-l036.jpg")
    second = square("wheel-m105.jpg")
    closed = square("ppr003-005.jpg")

    def play(*frames):
        for frame in frames:
            manager.process(lambda **kwargs: frame, 0)
        return manager.output()

    assert play(first, first, closed, closed).item["preset"] == "gun_old"
    assert play(second, second, closed).item["preset"] == "gun_old"
    assert play(closed).item["preset"] == "bow"
    manager.process(lambda **kwargs: closed, 60)
    assert manager.output().item["preset"] == "bow"
    # A last-second change within one direction must discard the previous candidate.
    result = play(first, first, second, closed, closed)
    assert result.wheel_selection == "left" and result.item is None
    assert play(first, first, closed, closed).item["preset"] == "gun_old"
    assert play(None).item is None


def test_marker_alone_and_uncertain_icons_never_choose_a_preset(pack):
    manager = DetectionManager(pack)
    left = square("wheel-l036.jpg")
    closed = square("ppr003-005.jpg")
    # Simulate another effect with exactly the same artwork.
    icons = manager.wheel.reader.icons
    index = DIRECTIONS.index("left")
    templates = icons.templates[index]
    templates.extend([(x, y, patch, "off") for x, y, patch, _ in templates])
    for frame in (left, left, closed, closed):
        manager.process(lambda **kwargs: frame, 0)
    assert manager.output().wheel_selection == "left"
    assert manager.output().item is None


def test_missing_icon_archive_still_allows_direction_tracking(pack, tmp_path):
    profile = tmp_path / "external"
    profile.mkdir()
    for filename in ("profile.json", "menu.onnx"):
        (profile / filename).write_bytes((pack.shared / filename).read_bytes())
    manager = DetectionManager(Pack(tmp_path, "rdr2.exe", profile / "profile.json"))
    assert "wheel_icons.npz" in manager.warnings
    reading = manager.wheel.inspect(square("wheel-m105.jpg"))
    assert reading.highlight == "left" and reading.preset is None


@pytest.mark.parametrize("interrupt", ["other_tab", "unstable", "capture_error", "focus_loss"])
def test_invalid_or_interrupted_highlight_never_commits_a_stale_position(pack, interrupt):
    manager = DetectionManager(pack)
    left = square("rmenu04-001.jpg")
    closed = Image.new("RGB", (432, 432))

    def step(frame):
        manager.process(lambda **kwargs: frame, 0)

    step(left)
    step(left)
    if interrupt == "focus_loss":
        manager.reset()
    elif interrupt == "capture_error":
        step(None)
    elif interrupt == "unstable":
        step(square("wheel-l018.jpg"))
    else:
        step(square("wheel-a056.jpg"))
    step(closed)
    step(closed)
    assert manager.output().wheel_selection is None
    assert manager.output().item is None


def test_marker_profile_can_be_disabled_and_restored_without_copying_weights(pack):
    cfg = pack.feedback.radial
    assert RadialMenu().override(cfg.as_dict()) == cfg
    pack.feedback = replace(pack.feedback, radial=replace(cfg, enabled=False))
    assert not pack.needs_capture and not pack.can_switch
    pack.save()
    reloaded = Pack(pack.folder.parent, pack.exe, pack.shared / "profile.json")
    assert not reloaded.feedback.radial.enabled
    assert reloaded.feedback.radial == replace(cfg, enabled=False)
    assert not (pack.folder / "menu.onnx").exists()


@pytest.mark.parametrize("settings", [
    {"marker": "invalid"},
    {"marker": "red_arc"},
    {"model": "menu.onnx", "icons": True},
    {"model": "menu.onnx", "marker": "red_arc", "icons": "yes"},
    {"model_region": [0, 0, .6, .6]},
    {"model": "menu.onnx", "model_region": [0, .5, 1, .6]},
])
def test_invalid_marker_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        RadialMenu().override(settings)
