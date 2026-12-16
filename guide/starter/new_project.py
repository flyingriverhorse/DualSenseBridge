"""Create a training workspace for one game's local screenshots."""

import argparse
import json
from pathlib import Path
import re
from shutil import copyfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
# This is a source of Python modules only. Never copy a game's data, settings or weights.
REFERENCE = REPO / "training" / "games" / "007_first_light" / "hud"


def create(folder: Path, *, first_person: bool = False, radial_menu: bool = False) -> None:
    """Prepare common data tables and only copy HUD processing tools for icon projects."""
    folder = folder.resolve()
    game = folder.name
    if not re.fullmatch(r"[a-z0-9][a-z0-9_]*", game) or game == "off":
        raise ValueError("Choose a new game ID with lowercase letters, digits and underscores.")
    if folder.exists():
        raise FileExistsError(f"Choose a new folder. Already exists: {folder}")
    presets = json.loads((REPO / "profiles/profiles.json").read_text(encoding="utf-8"))["_presets"]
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
    if radial_menu:
        config["radial_menu"] = True
    if first_person:
        config.update(mode="first_person", preset="off", input_size=[160, 128], confidence=0.85)
    folder.mkdir(parents=True)
    (folder / "screenshots").mkdir()
    (folder / "cnn").mkdir()
    for path, obj in [
        (folder / "cnn" / "config.json", config),
        (folder / "presets.json", sorted(presets)),
    ]:
        path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")
    (folder / "labels.csv").write_text("file,session,label\n", encoding="utf-8")
    (folder / "splits.csv").write_text("session,split\n", encoding="utf-8")
    if first_person:
        return
    for name in ("src", "src/detection"):
        (folder / name).mkdir()
    for name in ("src", "src/detection", "cnn"):
        (folder / name / "__init__.py").touch()
    extractor = Path("src/detection/hud_cnn.py")
    copyfile(REPO / extractor, folder / extractor)
    for name in ("requirements.txt", "requirements-cuda.txt"):
        copyfile(REFERENCE / name, folder / "cnn" / name)
    copyfile(REPO / "training/onnx_graph.py", folder / "cnn/onnx_graph.py")
    for name in ("prepare.py", "train.py", "evaluate.py", "export.py"):
        text = (REFERENCE / name).read_text(encoding="utf-8")
        text = text.replace("from training.onnx_graph import", "from .onnx_graph import")
        # Only the help text and the human-readable ONNX graph title name the reference game.
        text = text.replace("007 First Light HUD CNN", f"{game} HUD CNN")
        text = text.replace("007 icon CNN", "game icon CNN")
        (folder / "cnn" / name).write_text(text, encoding="utf-8", newline="\n")
    for name in ("data.py", "local.py"):
        copyfile(HERE / name, folder / "cnn" / name)


def main() -> None:
    """Create the workspace named on the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New folder named for the game, e.g. my_game")
    parser.add_argument(
        "--first-person", action="store_true", help="Prepare RGB views without a HUD icon"
    )
    parser.add_argument(
        "--radial-menu", action="store_true", help="Detect the game's centered selection wheel"
    )
    args = parser.parse_args()
    try:
        create(args.folder, first_person=args.first_person, radial_menu=args.radial_menu)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Created {args.folder.resolve()}. Edit cnn/config.json before preparing images.")


if __name__ == "__main__":
    main()
