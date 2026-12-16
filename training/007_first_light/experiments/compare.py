"""Compare two frozen runs on validation only, including a one-pixel alignment stress test."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from src.detection.hud_cnn import CnnModel

from .reference import data, evaluate

HERE = Path(__file__).resolve().parent


def compare() -> dict:
    """Compare untouched and shifted validation grids. Translations are correlated views."""
    hud, labels = data.configuration(data.ROOT)
    rows = [row for row in data.read_records(data.ROOT) if row.split == "validation"]
    grids = [data.read_grid(data.ROOT, row) for row in rows]
    results = {}
    for name, directory in [
        ("augmentation", data.ROOT),
        ("no_augmentation", HERE / "no_augmentation"),
    ]:
        path = directory / "model.onnx"
        model = CnnModel(path, hud["classes"])
        history = json.loads((directory / "history.json").read_text(encoding="utf-8"))
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != history["model_sha256"]:
            raise ValueError(f"{name} has a stale training history.")
        result = {"model_sha256": digest, "best_epoch": history["best_epoch"], "errors": []}
        for view, shifts in [
            ("original", [(0, 0)]),
            ("translations", [(1, 0), (-1, 0), (0, 1), (0, -1)]),
        ]:
            truth = []
            decisions = []
            for row, grid in zip(rows, grids):
                if grid[[0, -1], :].any() or grid[:, [0, -1]].any():
                    raise ValueError("A zero border is required for translation.")
                for dy, dx in shifts:
                    item, _ = model.classify(np.roll(grid, (dy, dx), axis=(0, 1)))
                    predicted = item["preset"] if item else data.UNKNOWN
                    truth.append(labels.index(row.label))
                    decisions.append(labels.index(predicted))
                    if view == "original" and predicted != row.label:
                        result["errors"].append(
                            {"file": row.name, "expected": row.label, "predicted": predicted}
                        )
            result[view] = evaluate.summarize(truth, decisions, labels)
        results[name] = result
    return results


def main() -> None:
    """Show or refresh the validation comparison without loading test PGM files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    results = compare()
    for name, run in results.items():
        print(name, run["original"]["correct"], run["translations"]["correct"])
    if args.write:
        (HERE / "comparison.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
