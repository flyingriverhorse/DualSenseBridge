"""Exercise the training guide on a new game with small, artificial HUD shapes."""

from importlib import import_module
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
from PIL import Image
import pytest

from guide.starter.new_project import create


@pytest.fixture
def local(tmp_path: Path, monkeypatch):
    """Make three independent sessions of distinct corner shapes in the upper left."""
    folder = tmp_path / "training projects" / f"sample_{uuid4().hex}"
    create(folder, radial_menu=True)
    path = folder / "cnn/config.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    settings["exe"] = "ClientWindow.exe"
    settings["region"] = [0, 0, 0.5, 0.5]
    settings["classes"] = [
        {"name": "Hold", "preset": "charge_hold"},
        {"name": "Look", "preset": "investigate"},
    ]
    path.write_text(json.dumps(settings), encoding="utf-8")
    labels = ["file,session,label"]
    splits = ["session,split"]
    for session, split in enumerate(("train", "validation", "test")):
        splits.append(f"s{session},{split}")
        for index, label in enumerate(("charge_hold", "investigate", "unknown")):
            # One connected glyph. Vary thickness across sessions so no two masks are equal.
            frame = np.zeros((200, 400), dtype=np.uint8)
            icon = frame[30:52, 100:144]
            icon[: 3 + session, :] = 255
            icon[:, index * 18 : index * 18 + 5] = 255
            name = f"view_{session}_{index}.png"
            Image.fromarray(frame).save(folder / "screenshots" / name)
            labels.append(f"{name},s{session},{label}")
    (folder / "labels.csv").write_text("\n".join(labels), encoding="utf-8-sig")
    (folder / "splits.csv").write_text("\n".join(splits), encoding="utf-8")
    # Use a unique package name so each test runs its own generated modules.
    monkeypatch.syspath_prepend(str(folder.parent))
    return import_module(f"{folder.name}.cnn.local")


def test_new_project_is_empty_and_never_overwrites(tmp_path):
    """The project copies code and preset IDs without adopting another game's data."""
    game = tmp_path / "my_game"
    create(game)
    settings = json.loads((game / "cnn/config.json").read_text())
    assert settings["game"] == game.name and settings["exe"] == "my_game.exe"
    assert (game / "labels.csv").read_text().splitlines() == ["file,session,label"]
    assert (game / "splits.csv").read_text().splitlines() == ["session,split"]
    assert not list((game / "screenshots").iterdir()) and not list(game.rglob("*.onnx"))
    for name in ("requirements.txt", "requirements-cuda.txt"):
        assert (game / "cnn" / name).is_file()
    with pytest.raises(FileExistsError):
        create(game)
    with pytest.raises(ValueError):
        create(tmp_path / "off")


def test_local_input_checks_and_audit(local):
    """Reject session leakage, missing inputs, copies and edits after preparation."""
    project = local.PROJECT
    splits = project / "splits.csv"
    plan = splits.read_text()
    splits.write_text(plan + "\ns0,test")
    with pytest.raises(ValueError, match="one split"):
        local.prepare_dataset()
    splits.write_text(plan)
    source = project / "screenshots/view_2_1.png"
    original = source.read_bytes()
    source.unlink()
    with pytest.raises(ValueError, match="inside screenshots"):
        local.prepare_dataset()
    source.write_bytes((project / "screenshots/view_1_0.png").read_bytes())
    with pytest.raises(ValueError, match="duplicates"):
        local.prepare_dataset()
    assert not (project / "cnn/images").exists()
    source.write_bytes(original)
    local.prepare_dataset()
    assert local.prepare.audit(local.ROOT, project / "screenshots") == 9
    assert len(list((project / "cnn/images").glob("*.pgm"))) == 9
    with pytest.raises(FileExistsError, match="already exists"):
        local.prepare_dataset()
    labels = project / "labels.csv"
    labels.write_text(
        labels.read_text(encoding="utf-8-sig").replace("s2,unknown", "s2,investigate")
    )
    with pytest.raises(ValueError, match="labels or splits changed"):
        local.prepare.audit(local.ROOT, project / "screenshots")


def test_game_settings_match_app_requirements(local):
    """Reject invalid Windows executables and a region too small for the app."""
    path = local.ROOT / "config.json"
    settings = json.loads(path.read_text())
    for name in (".hidden.exe", "CON.exe", "C:/launcher.exe", "client"):
        path.write_text(json.dumps({**settings, "exe": name}))
        with pytest.raises(ValueError, match="game process name"):
            local.data.configuration(local.ROOT)
    path.write_text(json.dumps({**settings, "region": [0, 0, 0.0001, 0.4]}))
    with pytest.raises(ValueError, match="region"):
        local.data.configuration(local.ROOT)


def test_export_and_stage_an_independent_game(local):
    """Train a different number and order of labels and verify the exported profile pair."""
    pytest.importorskip("torch")
    train = import_module(f"{local.PROJECT.name}.cnn.train")
    local.prepare_dataset()
    train.build(local.ROOT, augment=True)
    model = local.ROOT / "model.onnx"
    with pytest.raises(ValueError, match="cnn.evaluate"):
        local.stage_profile(model)
    metrics = local.evaluate(local.ROOT)
    assert metrics["labels"] == ["charge_hold", "investigate", "unknown"]
    assert metrics["splits"]["test"]["count"] == 3
    report = local.ROOT / "metrics.json"
    report.write_text("{}")
    with pytest.raises(ValueError, match="evaluation no longer matches"):
        local.stage_profile(model)
    report.write_text(json.dumps(metrics))
    local.stage_profile(model)
    package = local.PROJECT / "package/profiles" / local.PROJECT.name
    config = json.loads((local.ROOT / "config.json").read_text())
    profile = json.loads((package / "profile.json").read_text())
    assert profile["_exe"] == ["clientwindow.exe"]
    assert profile["detection"]["radial"] == {"enabled": True}
    assert profile["hud"] == {
        "classifier": "cnn",
        "region": config["region"],
        "classes": config["classes"],
    }
    assert (package / "model.onnx").read_bytes() == model.read_bytes()
    with pytest.raises(FileExistsError, match="previous package"):
        local.stage_profile(model)
