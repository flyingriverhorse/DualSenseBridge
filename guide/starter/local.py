"""Prepare local HUD examples or stage a checked model for a portable game profile."""

import argparse
from collections import Counter
import csv
from dataclasses import asdict, fields
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image

from src.detection.hud_cnn import icon_grid

from . import data, prepare
from .data import PROJECT, ROOT, Record
from .evaluate import evaluate


def prepare_dataset() -> None:
    """Extract the reviewed screenshots into a fresh dataset and audit it before saving."""
    settings, _ = data.configuration(ROOT)
    selected = data.selection()
    if any((ROOT / name).exists() for name in ("images", "csv")):
        raise FileExistsError("Prepared data already exists. Use a fresh project for a new run.")
    captures = (PROJECT / "screenshots").resolve()
    counts = Counter()
    seen = {}
    with TemporaryDirectory(prefix="prepare-", dir=PROJECT) as temporary:
        stage = Path(temporary)
        (stage / "images").mkdir()
        (stage / "csv").mkdir()
        copyfile(ROOT / "config.json", stage / "config.json")
        (stage / "csv/config.sha256").write_text(
            sha256((stage / "config.json").read_bytes()).hexdigest() + "\n", encoding="ascii"
        )
        with (stage / "csv/samples.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=[f.name for f in fields(Record)], lineterminator="\n"
            )
            writer.writeheader()
            for file, (session, split, label) in selected.items():
                source = (captures / file).resolve()
                if source.parent != captures or not source.is_file():
                    raise ValueError(f"{file}: expected a file inside screenshots/.")
                with Image.open(source) as image:
                    item = prepare.extract(image, settings["region"])
                if item is None:
                    raise ValueError(
                        f"{file}: no single component. Check the region or set the frame aside."
                    )
                grid = prepare.encode(icon_grid(item.mask))
                name = source.stem + ".pgm"
                source_hash = sha256(source.read_bytes()).hexdigest()
                grid_hash = sha256(grid).hexdigest()
                for key in (source_hash, grid_hash):
                    if key in seen:
                        raise ValueError(f"{file} duplicates {seen[key]}. Keep one representative.")
                    seen[key] = file
                (stage / "images" / name).write_bytes(grid)
                height, width = item.mask.shape
                record = Record(
                    name,
                    label,
                    session,
                    split,
                    file,
                    source_hash,
                    grid_hash,
                    item.x,
                    item.y,
                    width,
                    height,
                    item.threshold,
                )
                writer.writerow(asdict(record))
                counts[split, label] += 1
        verified = prepare.audit(stage, captures)
        (stage / "images").rename(ROOT / "images")
        (stage / "csv").rename(ROOT / "csv")
    for (split, label), count in sorted(counts.items()):
        print(f"{split:12} {label:20} {count}")
    print(f"Verified {verified} sources and inputs.")


def stage_profile(path: Path) -> None:
    """Create a new external profile pair only for weights with a matching evaluation."""
    path = path.resolve()
    if path.name != "model.onnx" or not path.is_relative_to(PROJECT):
        raise ValueError("Choose this project's model.onnx.")
    settings, _ = data.configuration(ROOT)
    output = PROJECT / "package" / "profiles" / settings["game"]
    if output.exists():
        raise FileExistsError("Move the previous package aside before staging another model.")
    if not path.is_file() or not path.with_name("history.json").is_file():
        raise ValueError("Choose a model.onnx with its history.json from cnn.train.")
    if not path.with_name("metrics.json").is_file():
        raise ValueError(f'Run python -m cnn.evaluate --model "{path}" --write before packaging.')
    history = json.loads(path.with_name("history.json").read_text(encoding="utf-8"))
    report = json.loads(path.with_name("metrics.json").read_text(encoding="utf-8"))
    if history["model_sha256"] != sha256(path.read_bytes()).hexdigest():
        raise ValueError("The training history belongs to different weights.")
    prepare.audit(ROOT, PROJECT / "screenshots")
    if report != evaluate(ROOT, model_path=path):
        raise ValueError("The evaluation no longer matches this dataset and model.")
    profile = {
        "_exe": [settings["exe"].lower()],
        "preset": settings["preset"],
        "hud": {
            "classifier": "cnn",
            "region": settings["region"],
            "classes": settings["classes"],
        },
    }
    if settings.get("radial_menu"):
        profile["detection"] = {"radial": {"enabled": True}}
    output.mkdir(parents=True)
    copyfile(path, output / "model.onnx")
    (output / "profile.json").write_text(
        json.dumps(profile, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Staged {output}")


def main() -> None:
    """Select a local preparation or packaging step. Nothing is installed automatically."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare", help="Build and audit the labeled dataset")
    package = commands.add_parser("package", help="Stage a profile from a reviewed export")
    package.add_argument("--model", type=Path, default=ROOT / "model.onnx")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            prepare_dataset()
        else:
            stage_profile(args.model)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
