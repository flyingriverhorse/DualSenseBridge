"""Exercise optional menu classifiers with the desktop capture loop."""

from dataclasses import replace
import json

import pytest

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from src.games.vision import RadialMenu
from test_detection_manager import CLOSED, scenario
from test_equipment import AREA, prop


MENU = {"enabled": True, "model": "menu.onnx", "region": [0.1, 0.3, 0.4, 0.4],
        "input_size": [48, 48], "open_threshold": 0.85}


@pytest.mark.parametrize("change", [
    {"model": "../escape.onnx"}, {"model": "sub/folder.onnx"}, {"model": "menu.png"},
    {"model": 1}, {"input_size": [0, 0]}, {"input_size": [True, 1]}, {"input_size": [512, 513]},
    {"reference": "visuals/other.png"}, {"open_threshold": 0.2},
])
def test_bad_menu_classifiers_do_not_start_capture(change):
    with pytest.raises(ValueError):
        RadialMenu().override({**MENU, **change})


def test_menu_weights_are_loaded_from_the_game_and_survive_a_personal_toggle(tmp_path):
    source = tmp_path / "shared" / "profile.json"
    source.parent.mkdir()
    source.write_text(json.dumps({"detection": {"radial": MENU}}))
    (source.parent / "menu.onnx").write_bytes(b"test")
    pack = Pack(tmp_path / "personal", "fixture.exe", source)
    assert pack.feedback.radial.as_dict() == MENU
    assert not pack.needs_capture
    assert pack.visual_model("menu.onnx", pack.defaults.radial.model) == source.parent / "menu.onnx"
    pack.feedback = pack.feedback.override({"radial": {"enabled": False}})
    pack.save()
    restored = Pack(tmp_path / "personal", pack.exe, source)
    assert restored.feedback.radial.as_dict() == {**MENU, "enabled": False}
    assert restored.feedback.radial.override({"enabled": True}).as_dict() == MENU
    assert RadialMenu().override({"model": "wheel.onnx"}).open_threshold == .85


def test_a_menu_classifier_only_pauses_recognition_and_never_chooses_an_item(tmp_path, monkeypatch):
    from src.detection import radial

    pack = scenario(tmp_path, with_view=True)
    pack.feedback = replace(pack.feedback, radial=RadialMenu().override(MENU))
    path = pack.folder / "menu.onnx"
    path.write_bytes(b"test")
    readings = iter([None, None, 0, 0, None, None, None])
    seen = []

    class Classifier:
        def __init__(self, file, size, count, confidence):
            assert (file, size, count, confidence) == (path, (48, 48), 1, .85)

        def predict(self, image):
            index = next(readings)
            return index, .99 if index is not None else .1

    monkeypatch.setattr(radial, "SceneModel", Classifier)
    manager = DetectionManager(pack)
    assert not manager.warnings

    def grab(region):
        seen.append(region)
        return prop(11 if n < 2 else 22) if tuple(region) == tuple(AREA) else CLOSED

    for n in range(7):
        seen.clear()
        manager.process(grab, n * .1)
        decision = manager.output()
        if n == 0:
            assert decision.item is None
        else:
            assert decision.item["name"] == ("Scanner" if n < 6 else "Gloves")
        assert decision.suspend_buttons == (2 <= n <= 4)
        assert len(seen) == (1 if decision.suspend_buttons else 2)


def test_unreadable_menu_model_leaves_held_item_recognition_available(tmp_path):
    pack = scenario(tmp_path, with_view=True)
    pack.feedback = replace(pack.feedback, radial=RadialMenu().override(MENU))
    manager = DetectionManager(pack)
    assert manager.wheel is None and manager.available
    assert "menu" in manager.warnings and "model" in manager.warnings
    for now in (1., 1.1):
        manager.process(lambda region: prop(11), now)
    assert manager.output().item["name"] == "Scanner"


def test_invalid_menu_outputs_disable_only_that_source(tmp_path, monkeypatch):
    from src.detection import radial

    pack = scenario(tmp_path, with_view=True)
    pack.feedback = replace(pack.feedback, radial=RadialMenu().override(MENU))
    (pack.folder / "menu.onnx").write_bytes(b"test")

    class WrongOutputs:
        def predict(self, frame):
            raise ValueError("Unexpected output count")

    monkeypatch.setattr(radial, "SceneModel", lambda *args: WrongOutputs())
    manager = DetectionManager(pack)
    for now in (1., 1.1):
        manager.process(lambda region: prop(11), now)
    assert manager.output().item["name"] == "Scanner"
    assert manager.wheel is None and not manager.output().suspend_buttons
    assert "menu output unavailable" in manager.warnings
