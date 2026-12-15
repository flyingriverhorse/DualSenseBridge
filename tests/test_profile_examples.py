"""Replay the portable JSON examples from the user guide with artificial game frames."""

import json
from pathlib import Path
import re

from PIL import Image

from scripts.demo_visuals import open_wheel, scanner
from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from src.games.bridge_profiles import read_profiles
from src.games.feedback import Feedback
from test_equipment import prop


def examples():
    """Read the actual guide, so examples stay compatible with profile validation."""
    path = Path(__file__).resolve().parents[1] / "profiles" / "README.md"
    blocks = re.findall(r"```json\n(.*?)\n```", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    return [json.loads(block) for block in blocks]


def test_documented_visual_folder_confirms_an_item_without_controller_input(tmp_path):
    profile, _, _ = examples()
    game = tmp_path / "example_game"
    visuals = game / "visuals"
    visuals.mkdir(parents=True)
    scanner().save(visuals / "scanner.png")
    prop(22).save(visuals / "lantern.png")
    path = game / "profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    pack = Pack(tmp_path / "user", profile["_exe"][0], path)
    pack.feedback.validate_presets(read_profiles()["_presets"])
    assert not pack.enabled and pack.needs_capture and not pack.feedback.controller
    manager = DetectionManager(pack)
    blank = Image.new("RGB", (240, 240), "#191919")
    previous = None
    for use, image in enumerate((scanner(), prop(22), scanner())):
        # Keep the wheel identical. Only the equipped item changes between selections.
        menu = iter([open_wheel(), open_wheel(), blank, blank, blank])
        frames = {pack.feedback.equipment.region: image}

        def grab(region=None, *, center=False):
            return next(menu) if center else frames[region]

        for i in range(5):
            manager.process(grab, use + i * .1)
            if i < 4:
                assert manager.output().item == previous
        previous = pack.feedback.equipment.samples[use % 2].item()
        assert manager.output().item == previous


def test_wheel_guide_uses_the_same_automatic_settings_as_the_portable_profile():
    path = Path(__file__).resolve().parents[1] / "guide" / "radial" / "README.md"
    section, classifier = re.findall(r"```json\n(.*?)\n```", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    wheel = json.loads(section)
    assert wheel == {"enabled": True}
    profile, _, _ = examples()
    assert profile["detection"]["radial"] == wheel
    assert Feedback.from_game(profile).radial.as_dict() == wheel
    menu = json.loads(classifier)
    assert menu["model"] == "menu.onnx" and "reference" not in menu
    assert Feedback().override({"radial": menu}).radial.as_dict() == menu


def test_documented_alternate_hud_areas_and_button_rules():
    _, hud, buttons = examples()
    settings = Feedback().override({"hud": hud})
    assert [a.name for a in settings.hud_regions] == ["Right", "Left"]
    rules = Feedback.from_game(buttons)
    rules.validate_presets(read_profiles()["_presets"])
    assert rules.controller and not rules.driving and not rules.hud
    assert rules.keep_after_release == ("D-pad Left", "D-pad Right")


def test_rdr2_guide_matches_the_installed_wheel_settings():
    root = Path(__file__).resolve().parents[1]
    guide = root / "guide/examples/red_dead_redemption_2/README.md"
    block, = re.findall(r"```json\n(.*?)\n```", guide.read_text(encoding="utf-8"), flags=re.DOTALL)
    profile = json.loads((root / "profiles/red_dead_redemption_2/profile.json").read_text(encoding="utf-8"))
    assert json.loads(block) == profile["detection"]["radial"]
    assert profile["choices"]["Carbine Repeater"] == "gun_old"
