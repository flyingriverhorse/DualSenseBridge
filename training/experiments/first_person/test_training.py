"""Train an isolated RGB game profile on generated views and replay it in the real detector."""

import json
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw
import pytest

from guide.starter.new_project import create


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Generate three recording sessions with a moving shape and an unrelated outer frame."""
    folder = tmp_path / "scanning_game"
    create(folder, first_person=True, radial_menu=True)
    config = folder / "cnn/config.json"
    settings = json.loads(config.read_text())
    settings.update(region=[0.25, 0.25, 0.5, 0.5], input_size=[48, 40], confidence=0.8)
    config.write_text(json.dumps(settings))
    labels = ["file,session,label"]
    splits = ["session,split"]
    names = ("investigate", "charge_hold", "unknown")
    for session, split in enumerate(("train", "validation", "test")):
        splits.append(f"s{session},{split}")
        for i, label in enumerate(names):
            for variant in range(3):
                color = [15, 15, 15]
                color[i] = 220 + session * 8 + variant
                image = Image.new("RGB", (192, 160), (32, session * 60, 99))
                draw = ImageDraw.Draw(image)
                draw.rectangle((48, 40, 143, 119), fill=tuple(color))
                x = 70 + 5 * variant + 2 * session
                draw.ellipse((x, 51, x + 36, 90), fill="white", outline="black", width=4)
                name = f"view_{session}_{i}_{variant}.png"
                image.save(folder / "screenshots" / name)
                labels.append(f"{name},s{session},{label}")
    (folder / "labels.csv").write_text("\n".join(labels))
    (folder / "splits.csv").write_text("\n".join(splits))
    return folder


def test_new_workspace_and_input_checks(project: Path) -> None:
    from training.experiments.first_person.data import load

    assert not list(project.rglob("*.pgm"))
    assert not list(project.rglob("*.py"))
    with pytest.raises(FileExistsError):
        create(project, first_person=True)
    data = load(project)
    assert data.config["preset"] == "off"
    assert data.labels == ["investigate", "charge_hold", "unknown"]
    assert data.examples[0].pixels.shape == (3, 40, 48)
    assert len(data.examples) == 27
    path = project / "splits.csv"
    old = path.read_text()
    path.write_text(old + "\ns0,test")
    with pytest.raises(ValueError, match="one split"):
        load(project)
    path.write_text(old)
    copyfile(project / "screenshots/view_0_1_0.png", project / "screenshots/view_2_1_0.png")
    with pytest.raises(ValueError, match="duplicate"):
        load(project)


def test_one_color_crop_cannot_leak_across_different_full_screenshots(project: Path) -> None:
    from training.experiments.first_person.data import load

    with Image.open(project / "screenshots/view_0_1_0.png") as original:
        original.putpixel((0, 0), (1, 2, 3))
        original.save(project / "screenshots/view_1_1_0.png")
    with pytest.raises(ValueError, match="duplicate"):
        load(project)


def test_export_and_replay_through_the_app(tmp_path: Path, project: Path) -> None:
    pytest.importorskip("torch")
    from src.detection.dynamic import Pack, bounds
    from src.detection.equipment import EquipmentDetector
    from src.detection.manager import DetectionManager
    from scripts.demo_visuals import open_wheel
    from training.experiments.first_person.train import train

    destination = tmp_path / "practice_run"
    train(project, destination, epochs=25, device="cpu")
    game = destination / project.name
    assert {p.name for p in game.iterdir()} == {"profile.json", "equipment.onnx"}
    result = json.loads((destination / "metrics.json").read_text())
    assert result["examples"] == {"train": 9, "validation": 9, "test": 9}
    assert result["max_logit_error"] < 1e-4
    assert result["test"]["accuracy"] == 1
    assert result["test"]["false_activations"] == 0
    assert len((destination / "history.csv").read_text().splitlines()) == 26
    assert len((destination / "samples.csv").read_text().splitlines()) == 28
    pack = Pack(tmp_path / "personal", "scanning_game.exe", game / "profile.json")
    assert not pack.enabled and pack.needs_capture and not pack.uses_icons
    assert not pack.feedback.controller and pack.feedback.radial.enabled
    assert not pack.feedback.radial.reference and not pack.feedback.radial.region
    assert not pack.path.exists()
    live = EquipmentDetector(pack)
    assert live.available and live.model is not None
    for i, expected in enumerate(("investigate", "charge_hold", None)):
        with Image.open(project / f"screenshots/view_2_{i}_0.png") as image:
            x, y, w, h = bounds((0, 0, *image.size), pack.feedback.equipment.region)
            crop = image.crop((x, y, x + w, y + h))
        live.reset()
        assert live.update(crop, 0)[0] is None
        found = live.update(crop, 0.2)[0]
        assert (found["preset"] if found else None) == expected
    # Replay an open wheel and two different hand views with the exported model.
    manager = DetectionManager(pack)
    blank = Image.new("RGB", (240, 240))
    assert manager.available and manager.wheel and not manager.warnings
    previous = None
    for i, effect in enumerate(("investigate", "charge_hold")):
        menu = iter([open_wheel(), open_wheel(), blank, blank, blank])
        with Image.open(project / f"screenshots/view_2_{i}_0.png") as original:
            view = original.convert("RGB")

        def grab(region=None, *, center=False):
            if center:
                return next(menu)
            x, y, w, h = bounds((0, 0, *view.size), region)
            return view.crop((x, y, x + w, y + h))

        for frame in range(5):
            manager.process(grab, i + frame * 0.1)
            if frame < 4:
                assert manager.output().item == previous
        previous = manager.output().item
        assert previous and previous["preset"] == effect
    assert not pack.path.exists()
    with pytest.raises(FileExistsError):
        train(project, destination, epochs=1, device="cpu")
