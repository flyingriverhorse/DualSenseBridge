"""First-person feedback uses a selected game crop, independent of the HUD icon model."""

from dataclasses import replace
import json
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw
import pytest

from src.detection.dynamic import Pack
from src.games.bridge_profiles import read_profiles
from src.games.feedback import Feedback


AREA = [.34, .51, .55, .46]
MODEL_CONFIG = {
    "enabled": True,
    "region": AREA,
    "model": "equipment.onnx",
    "classes": [{"name": "Scanner", "preset": "investigate"}, {"name": "Lantern", "preset": "light_all"}],
}


def prop(seed, shift=0, angle=0, background="#192221"):
    """Generate an abstract game prop with repeatable details and a changing backdrop."""
    rng = random.Random(seed)
    image = Image.new("RGB", (380, 260), background)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((36 + shift, 45, 332 + shift, 227), radius=28, fill="#22364f", outline="gray", width=4)
    for _ in range(75):
        x, y = shift + rng.randint(55, 305), rng.randint(60, 195)
        draw.rectangle((x, y, x + rng.randint(6, 20), y + rng.randint(4, 17)),
                       fill=rng.choice(["#07b2df", "#e7f8e2", "#ac4a04", "#0a1922", "#9d88ed"]))
    return image.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=background)


def equip_pack(tmp_path, duplicate=False):
    pack = Pack(tmp_path, "adventure.exe")
    samples = [{"name": "Scanner", "preset": "investigate", "image": pack.add_visual(prop(11))},
               {"name": "Lantern", "preset": "light_all", "image": pack.add_visual(prop(11 if duplicate else 22))}]
    pack.feedback = pack.feedback.override({"equipment": {"enabled": True, "region": AREA, "samples": samples}})
    pack.enabled = True
    pack.save()
    return Pack(tmp_path, "adventure.exe")


def test_first_person_examples_persist_without_any_icon_and_follow_moving_props(tmp_path):
    from src.detection.equipment import EquipmentDetector

    pack = equip_pack(tmp_path)
    assert pack.region is None and not pack.uses_icons and pack.needs_capture and pack.enabled
    assert len(list((pack.folder / "visuals").glob("*.png"))) == 2
    detector = EquipmentDetector(pack)
    assert detector.update(prop(11), 0)[0] is None
    item, _ = detector.update(prop(11, 12, 4, "#6a6548"), .25)
    assert item == {"name": "Scanner", "preset": "investigate"}
    assert detector.update(prop(22), .45)[0] == item
    assert detector.update(prop(22, -9, -6, "#323184"), .65)[0]["preset"] == "light_all"
    assert detector.update(prop(333), .8)[0]["preset"] == "light_all"
    assert detector.update(prop(333), 1.8)[0] is None
    assert detector.match(Image.new("RGB", (320, 200)))[0] is None
    pack.feedback = replace(pack.feedback, equipment=replace(pack.feedback.equipment, enabled=False))
    pack.save()
    reloaded = Pack(tmp_path, pack.exe)
    assert not reloaded.needs_capture and len(reloaded.feedback.equipment.samples) == 2


def test_conflicting_example_presets_never_win_by_order(tmp_path):
    from src.detection.equipment import EquipmentDetector

    detector = EquipmentDetector(equip_pack(tmp_path, duplicate=True))
    assert detector.match(prop(11))[0] is None


def test_deleted_first_person_example_leaves_the_other_one_available(tmp_path):
    from src.detection.equipment import EquipmentDetector

    pack = equip_pack(tmp_path)
    (pack.folder / pack.feedback.equipment.samples[0].image).unlink()
    detector = EquipmentDetector(pack)
    assert detector.match(prop(22))[0]["preset"] == "light_all"
    assert detector.warning


@pytest.mark.parametrize("changes", [
    {"model": "../elsewhere.onnx"}, {"model": "model.bin"}, {"classes": []},
    {"classes": [{"name": "A", "preset": "invalid"}]}, {"region": None},
    {"samples": [{}]}, {"samples": [{"name": "A", "preset": "off", "image": "../bad.png"}]},
    {"enabled": 1}, {"confidence": 1.1}, {"input_size": [1024, 64]}, {"input_size": [64.5, 65]},
    {"classes": [MODEL_CONFIG["classes"][0]] * 2}, {"model": "", "classes": [], "samples": []},
])
def test_bad_first_person_settings_cannot_start_capture(changes):
    with pytest.raises(ValueError):
        feedback = Feedback().override({"equipment": {**MODEL_CONFIG, **changes}})
        feedback.validate_presets(read_profiles()["_presets"])


def test_separate_rgb_model_reads_only_its_profile_and_rejects_unknown_logits(tmp_path, monkeypatch):
    from src.detection.equipment import EquipmentDetector
    from src.detection import scene_cnn

    path = tmp_path / "source" / "profile.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"detection": {"equipment": {**MODEL_CONFIG, "input_size": [128, 96]}}}))
    model_path = path.with_name("equipment.onnx")
    model_path.write_bytes(b"fake")
    opened = []

    class Net:
        def __init__(self):
            self.output = iter([[6, 0, 0], [1, 1, 5], [2, 1.9, 0], [5, 4]])

        def setInput(self, blob):
            assert blob.shape == (1, 3, 96, 128)
            assert np.allclose(blob[0, :, 3, 5], [1, .5, 0], atol=.01)

        def forward(self):
            return np.array([next(self.output)], dtype=np.float32)

    def load(filename):
        opened.append(Path(filename))
        return Net()

    monkeypatch.setattr(scene_cnn.cv2.dnn, "readNetFromONNX", load)
    pack = Pack(tmp_path / "local", "first.exe", path)
    assert pack.needs_capture and not pack.uses_icons
    detector = EquipmentDetector(pack)
    assert opened == [model_path]
    image = Image.new("RGB", (250, 150), (255, 128, 0))
    assert detector.match(image)[0] == MODEL_CONFIG["classes"][0]
    assert detector.match(image)[0] is None
    assert detector.match(image)[0] is None
    assert detector.match(image)[0] is None and detector.warning


def test_personal_overrides_preserve_shared_equipment_model(tmp_path):
    source = tmp_path / "profile.json"
    source.write_text(json.dumps({"detection": {"equipment": MODEL_CONFIG}}))
    pack = Pack(tmp_path / "local", "first.exe", source)
    assert pack.feedback.equipment.enabled and pack.needs_capture
    pack.feedback = pack.feedback.override({"equipment": {"enabled": False}})
    pack.save()
    loaded = Pack(tmp_path / "local", "first.exe", source)
    assert not loaded.needs_capture
    assert loaded.feedback.equipment.classes == loaded.defaults.equipment.classes
    assert loaded.feedback.equipment.model == "equipment.onnx"


def test_personal_switches_follow_new_profile_models_without_copying_the_old_labels(tmp_path):
    source = tmp_path / "profile.json"
    shared = {"equipment": MODEL_CONFIG, "radial": {"enabled": True}}
    source.write_text(json.dumps({"detection": shared}))
    pack = Pack(tmp_path / "local", "first.exe", source)
    pack.enabled = True
    pack.feedback = pack.feedback.override({"driving": {"enabled": True}})
    pack.save()
    personal = json.loads(pack.path.read_text())["detection"]
    assert "equipment" not in personal and "radial" not in personal

    shared["equipment"] = dict(MODEL_CONFIG, region=[.2, .4, .6, .5], confidence=.91)
    source.write_text(json.dumps({"detection": shared}))
    loaded = Pack(tmp_path / "local", "first.exe", source)
    assert loaded.enabled and loaded.feedback.equipment.region == (.2, .4, .6, .5)
    assert loaded.feedback.equipment.confidence == .91
    loaded.feedback = loaded.feedback.override({"equipment": {"enabled": False}})
    loaded.save()
    assert json.loads(loaded.path.read_text())["detection"]["equipment"] == {"enabled": False}
    assert not Pack(tmp_path / "local", "first.exe", source).feedback.equipment.enabled
