"""Exercise actual game profiles and the two-frame confirmation loop on saved screens."""

import json
from pathlib import Path
import pytest

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from .data import GAMES, ROOT, load
from .replay import create_profile, run_sequence, summarize
from .tasks import selected


@pytest.mark.parametrize("game", GAMES)
@pytest.mark.parametrize("revised", [False, True])
def test_saved_models_are_readable_without_a_running_game(game, revised, tmp_path):
    models = ROOT / game / ("layout_jitter" if revised else "") / "models"
    jobs = selected(game, models)
    config = create_profile(game, jobs)
    assert json.loads((models / "profile.json").read_text(encoding="utf-8")) == config
    assert "hud" not in config
    assert not config["detection"]["hud"]["enabled"]
    assert "slots" not in config["detection"]["radial"]
    obj = Pack(tmp_path, "offline.exe", models / "profile.json")
    manager = DetectionManager(obj)
    assert manager.available and manager.wheel and manager.equipment
    assert not manager.warnings and not manager.detector
    assert not Path(obj.path).exists()
    frames = [f for f in load(game) if f.split == "test"]
    log = run_sequence(game, frames, manager)
    assert any(step["paused"] for step in log)
    assert any(step["held"] == "map" for step in log)
    if revised:
        assert all(step["passed"] for step in log)
        additional = run_sequence(game, load(game, confirmation=True), manager)
        assert additional and all(step["passed"] for step in additional)
        assert (models / "equipment.onnx").read_bytes() == (
            ROOT / game / "models/equipment.onnx"
        ).read_bytes()
    assert not manager.warnings
    assert not Path(obj.path).exists()


def test_mismatched_weights_are_rejected_before_inference(tmp_path):
    game = GAMES[0]
    original = ROOT / game / "models/training.json"
    (tmp_path / "training.json").write_bytes(original.read_bytes())
    (tmp_path / "equipment.onnx").write_bytes(b"not the recorded model")
    with pytest.raises(ValueError, match="Wrong weights"):
        selected(game, tmp_path)


def test_metric_counts_a_wrong_nonempty_label_and_an_unwanted_activation():
    truth = ["book", "book", "bag", "unknown", "unknown"]
    result = summarize(("book", "bag", "unknown"), truth, ["book", "bag", "bag", "book", "unknown"])
    assert result["total"] == 5 and result["correct"] == 3
    assert result["false_activations"] == 1
    assert result["confusion"]["book"]["bag"] == 1
    assert result["confusion"]["unknown"]["book"] == 1
