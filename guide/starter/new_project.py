"""Create a self-contained training workspace for one game's local screenshots."""

import argparse
import json
from pathlib import Path
import re
from shutil import copyfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
# This is a source of Python modules only. Never copy a game's data, settings or weights.
REFERENCE = REPO / "training" / "007_first_light" / "cnn"


def create(folder: Path) -> None:
    """Copy the trainer and live extractor into a new workspace without changing the app."""
    folder = folder.resolve()
    game = folder.name
    if not re.fullmatch(r"[a-z0-9][a-z0-9_]*", game) or game == "off":
        raise ValueError("Choose a new game ID with lowercase letters, digits and underscores.")
    if folder.exists():
        raise FileExistsError(f"Choose a new folder. Already exists: {folder}")
    presets = json.loads((REPO / "profiles.json").read_text(encoding="utf-8"))["_presets"]
    config = {
        "game": game,
        "exe": f"{game}.exe",
        "preset": "light_all",
        "region": [0.55, 0.60, 0.40, 0.30],
        "classes": [
            {"name": "Inspect", "preset": "investigate"},
            {"name": "Charge", "preset": "charge_hold"},
        ],
    }
    folder.mkdir(parents=True)
    for name in ("screenshots", "src", "src/detection", "cnn"):
        (folder / name).mkdir()
    for name in ("src", "src/detection", "cnn"):
        (folder / name / "__init__.py").touch()
    extractor = Path("src/detection/hud_cnn.py")
    copyfile(REPO / extractor, folder / extractor)
    for name in ("requirements.txt", "requirements-cuda.txt"):
        copyfile(REFERENCE / name, folder / "cnn" / name)
    for name in ("prepare.py", "train.py", "evaluate.py", "export.py"):
        text = (REFERENCE / name).read_text(encoding="utf-8")
        # Only the help text and the human-readable ONNX graph title name the reference game.
        text = text.replace("007 First Light HUD CNN", f"{game} HUD CNN")
        text = text.replace("007 icon CNN", "game icon CNN")
        (folder / "cnn" / name).write_text(text, encoding="utf-8", newline="\n")
    for name in ("data.py", "local.py"):
        copyfile(HERE / name, folder / "cnn" / name)
    for path, obj in [
        (folder / "cnn" / "config.json", config),
        (folder / "presets.json", sorted(presets)),
    ]:
        path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")
    (folder / "labels.csv").write_text("file,session,label\n", encoding="utf-8")
    (folder / "splits.csv").write_text("session,split\n", encoding="utf-8")


def main() -> None:
    """Create the workspace named on the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New folder named for the game, e.g. my_game")
    args = parser.parse_args()
    try:
        create(args.folder)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Created {args.folder.resolve()}. Edit cnn/config.json before preparing images.")


if __name__ == "__main__":
    main()
