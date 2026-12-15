"""Score the fixed ONNX classifier on named splits, using exactly the live rejection rule."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from src.detection.hud_cnn import CnnModel, MIN_CONFIDENCE

from .data import ROOT, SPLITS, UNKNOWN, configuration, read_grid, read_records


def summarize(truth: list[int], predicted: list[int], labels: list[str]) -> dict:
    """Return counts and class-balanced measures. Rows are truth and columns are decisions."""
    if not truth or len(truth) != len(predicted) or labels[-1] != UNKNOWN:
        raise ValueError("Expected paired decisions and a final unknown class.")
    matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
    np.add.at(matrix, (truth, predicted), 1)
    classes = {}
    scores = []
    for i, name in enumerate(labels):
        correct = int(matrix[i, i])
        support, assigned = int(matrix[i].sum()), int(matrix[:, i].sum())
        f1 = 2 * correct / max(1, support + assigned)
        scores.append(f1)
        classes[name] = {
            "support": support,
            "precision": round(correct / max(1, assigned), 6),
            "recall": round(correct / max(1, support), 6),
            "f1": round(f1, 6),
        }
    hits = int(matrix.trace())
    return {
        "count": len(truth),
        "correct": hits,
        "accuracy": round(hits / len(truth), 6),
        "macro_f1": round(sum(scores) / len(scores), 6),
        "known_rejected": int(matrix[:-1, -1].sum()),
        "unknown_activated": int(matrix[-1, :-1].sum()),
        "confusion": matrix.tolist(),
        "classes": classes,
    }


def evaluate(directory: Path, *, model_path: Path | None = None) -> dict:
    """Evaluate the frozen export, pairing any mistakes with their reviewable input filenames."""
    hud, labels = configuration(directory)
    path = model_path if model_path is not None else directory / "model.onnx"
    model = CnnModel(path, hud["classes"])
    rows = read_records(directory)
    results = {}
    for split in SPLITS:
        truth = []
        decisions = []
        errors = []
        for row in rows:
            if row.split != split:
                continue
            item, _ = model.classify(read_grid(directory, row))
            label = item["preset"] if item else UNKNOWN
            truth.append(labels.index(row.label))
            decisions.append(labels.index(label))
            if row.label != label:
                errors.append({"file": row.name, "expected": row.label, "predicted": label})
        results[split] = {**summarize(truth, decisions, labels), "errors": errors}
    return {
        "model_sha256": sha256(path.read_bytes()).hexdigest(),
        "samples_sha256": sha256((directory / "csv" / "samples.csv").read_bytes()).hexdigest(),
        "config_sha256": sha256((directory / "config.json").read_bytes()).hexdigest(),
        "labels": labels,
        "minimum_score": MIN_CONFIDENCE,
        "splits": results,
    }


def main() -> None:
    """Print a fresh evaluation. Persist the test results only when explicitly requested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        type=Path,
        default=ROOT / "model.onnx",
        help="Evaluate a different ONNX export with the same data",
    )
    parser.add_argument(
        "--write", action="store_true", help="Write the report beside the evaluated model"
    )
    args = parser.parse_args()
    report = evaluate(ROOT, model_path=args.model)
    if args.write:
        path = (
            args.model.with_name("metrics.json")
            if args.model.name == "model.onnx"
            else args.model.with_suffix(".metrics.json")
        )
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    for split, result in report["splits"].items():
        print(
            f"{split} {result['correct']}/{result['count']} ({result['accuracy']:.1%}), macro F1 {result['macro_f1']:.3f}"
        )
        print(result["confusion"])
        if split == "test":
            for error in result["errors"]:
                print(error)


if __name__ == "__main__":
    main()
