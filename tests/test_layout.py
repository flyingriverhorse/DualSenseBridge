"""Check source entry points and standalone training projects after moving packages."""

import importlib
from pathlib import Path
import subprocess
import sys


REPO = Path(__file__).resolve().parents[1]


def test_modules_and_profiles_are_independent_of_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("src.controller.engine", "src.haptics.audio_haptics", "src.detection.hud_cnn",
                 "src.windows.game_watch", "src.games.feedback", "src.games.bridge_profiles"):
        importlib.import_module(name)
    from src.games.bridge_profiles import game_folders, profiles_path

    assert Path(profiles_path()) == REPO / "profiles/profiles.json"
    assert game_folders()["007_first_light"] == REPO / "profiles/007_first_light/profile.json"
    assert Path.cwd() == tmp_path


def test_training_starter_copies_the_actual_runtime_extractor(tmp_path):
    """Use the project's Python from an unrelated directory, as a new user might."""
    project = tmp_path / "first_game"
    subprocess.run([sys.executable, REPO / "guide/starter/new_project.py", project],
                   cwd=tmp_path, check=True, capture_output=True)
    file = Path("src/detection/hud_cnn.py")
    assert (project / file).read_bytes() == (REPO / file).read_bytes()
    assert (project / "cnn/onnx_graph.py").read_bytes() == (REPO / "training/onnx_graph.py").read_bytes()
    assert "from .onnx_graph import" in (project / "cnn/export.py").read_text(encoding="utf-8")
    subprocess.run([sys.executable, "-c", "from src.detection.hud_cnn import CnnModel; import cnn.prepare"],
                   cwd=project, check=True, capture_output=True)


def test_console_entry_points_still_have_their_original_paths():
    for name in ("app", "bridge", "dualsense_reader", "trigger_test"):
        launcher = REPO / "src" / f"{name}.py"
        assert launcher.is_file()
        assert 'if __name__ == "__main__"' in launcher.read_text(encoding="utf-8")
