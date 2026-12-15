"""Exercise actual game profiles and the two-frame confirmation loop on saved screens."""

from pathlib import Path
import pytest

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from .data import GAMES, ROOT, load
from .replay import create_profile, run_sequence, summarize
from .tasks import selected


@pytest.mark.parametrize("game", GAMES)
def test_saved_models_are_readable_without_a_running_game(game, tmp_path):
    models = ROOT / game / "models"
    jobs = selected(game, models)
    config = create_profile(game, jobs)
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
    assert not manager.warnings
    assert not Path(obj.path).exists()


def test_metric_counts_a_wrong_nonempty_label_and_an_unwanted_activation():
    truth = ["book", "book", "bag", "unknown", "unknown"]
    result = summarize(("book", "bag", "unknown"), truth, ["book", "bag", "bag", "book", "unknown"])
    assert result["total"] == 5 and result["correct"] == 3
    assert result["false_activations"] == 1
    assert result["confusion"]["book"]["bag"] == 1
    assert result["confusion"]["unknown"]["book"] == 1
