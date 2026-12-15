"""A new executable can use wheel feedback through JSON and PNG files alone."""

from dataclasses import replace
import json
from pathlib import Path
from shutil import copytree

from PIL import Image
import pytest

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from src.detection.radial import RadialDetector
from src.games import bridge_profiles
from src.games.vision import RadialMenu
from training.experiments.radial_menu.fixture import wheel


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "guide/examples/colored_wheel"
RADIAL = json.loads((EXAMPLE / "profile.json").read_text())["detection"]["radial"]


@pytest.fixture
def pack(tmp_path, monkeypatch):
    # The folder name is deliberately different from the example and the process.
    catalog = tmp_path / "profiles/profiles.json"
    catalog.parent.mkdir()
    catalog.write_bytes((ROOT / "profiles/profiles.json").read_bytes())
    monkeypatch.setattr(bridge_profiles, "profiles_path", lambda: str(catalog))
    copytree(EXAMPLE, tmp_path / "profiles" / "fresh_game")
    entry = bridge_profiles.read_profiles()["fresh_game"]
    return Pack(tmp_path / "local", entry["_exe"][0], bridge_profiles.game_folders()["fresh_game"])


def test_discovery_and_switching_from_profile_folder(pack):
    assert not pack.enabled and pack.can_switch and not pack.marker_only
    assert pack.exe == "sample_wheel.exe"
    pack.feedback.validate_presets(bridge_profiles.read_profiles()["_presets"])
    assert pack.item_presets() == {"Inspect": "investigate", "Charge": "charge_hold"}
    manager = DetectionManager(pack)
    assert manager.available and not manager.warnings
    assert manager.wheel.classifier is None
    closed = Image.new("RGB", (360, 360))
    active = None
    for sample in pack.feedback.radial.samples:
        frame = pack.visual(sample.image).resize(closed.size)
        for i, current in enumerate((frame, frame, closed, closed)):
            manager.process(lambda **kwargs: current, i * .08)
            decision = manager.output()
            assert decision.suspend_buttons == (i < 3)
            if i < 3:
                assert decision.item == active
        assert decision.wheel_selection == "top"
        assert decision.item["preset"] == sample.preset
        active = decision.item

    # A missing glyph or an unseen sector has no assigned effect.
    for slot in (0, 3):
        reading = manager.wheel.inspect_window(wheel(slot))
        assert reading.highlight and reading.preset is None
    assert manager.wheel.inspect_window(wheel([0, 3])).highlight is None
    assert manager.wheel.inspect_window(wheel(0, color="blue")).highlight is None


def test_personal_switch_does_not_copy_or_freeze_the_shared_layout(pack):
    cfg = pack.feedback.radial
    assert RadialMenu().override(cfg.as_dict()) == cfg
    pack.feedback = replace(pack.feedback, radial=replace(cfg, icons=False))
    pack.enabled = True
    pack.save()
    assert json.loads(pack.path.read_text())["detection"]["radial"] == {"enabled": True, "icons": False}
    loaded = Pack(pack.folder.parent, pack.exe, pack.shared / "profile.json")
    assert loaded.marker_only and loaded.feedback == pack.feedback
    image = loaded.visual(cfg.samples[0].image)
    reading = DetectionManager(loaded).wheel.inspect_window(image)
    assert reading.highlight == "top" and reading.preset is None
    assert not (pack.folder / "visuals").exists()


@pytest.mark.parametrize("count,offset", [(4, 45), (6, 30), (8, 0), (12, 15)])
def test_new_sector_counts_and_hues_need_no_reader_registration(count, offset):
    labels = [f"entry {i}" for i in range(count)]
    config = RadialMenu().override({"marker": {
        "color": "#00baff", "directions": labels, "offset": offset,
    }})
    detector = RadialDetector(config)
    assert config.tracks_marker and not config.icons
    for slot, expected in enumerate(labels):
        reading = detector.inspect(wheel(slot, count, offset, color="#00baff"))
        assert reading.visible and reading.highlight == expected and not reading.preset


@pytest.mark.parametrize("change", [
    {"color": "white"}, {"color": "#CCCCCC"}, {"center": [0]}, {"center": [.2, .5]},
    {"radius": float("nan")}, {"radius": True}, {"icon_radius": 1.5},
    {"directions": ["A", "B", "a"]}, {"directions": ["A"]}, {"typo": 7},
])
def test_invalid_layout_fails_before_capture(change):
    with pytest.raises(ValueError):
        RadialMenu().override({"marker": {**RADIAL["marker"], **change}})


def test_unusable_sample_cannot_silently_leave_a_partial_library(pack):
    name = pack.feedback.radial.samples[-1].image
    pack.pending_visuals[name] = wheel(0)
    manager = DetectionManager(pack)
    assert "Wheel samples unavailable" in manager.warnings
    sample = pack.visual(pack.feedback.radial.samples[0].image)
    assert manager.wheel.inspect_window(sample).preset is None


def test_wheel_examples_validate_paths_and_effects(pack):
    sample = RADIAL["samples"][0]
    with pytest.raises(ValueError, match="visuals"):
        RadialMenu().override({**RADIAL, "samples": [{**sample, "image": "../test.png"}]})
    with pytest.raises(ValueError, match="Unknown preset"):
        pack.feedback.validate_presets({"investigate"})
    with pytest.raises(ValueError):
        RadialMenu().override({"marker": RADIAL["marker"], "icons": True})


def test_offline_checker_rejects_competing_presets(pack, capsys):
    from guide.starter.check_wheel import check

    check(pack.shared, [])
    output = capsys.readouterr().out
    assert "top | investigate" in output and "top | charge_hold" in output
    images = pack.shared / "visuals"
    (images / "charge.png").write_bytes((images / "inspect.png").read_bytes())
    with pytest.raises(ValueError, match="inspect.png"):
        check(pack.shared, [])


def test_reference_and_model_visibility_gate_markers(pack):
    image = pack.visual("visuals/inspect.png")
    config = RadialMenu().override({**RADIAL, "region": [0, 0, 1, 1], "reference": "visuals/inspect.png"})
    assert RadialDetector(config, image).inspect(image).highlight == "top"
    # A model's closed decision suppresses marker reading even with a colored ring.
    config = RadialMenu().override({**RADIAL, "model": "menu.onnx"})
    model = ROOT / "profiles/red_dead_redemption_2/menu.onnx"
    detector = RadialDetector(config, model_path=model)
    detector.classifier.predict = lambda frame: (None, .1)
    assert detector.inspect(image).highlight is None
