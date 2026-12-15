"""Fit a per-game HUD classifier, export ONNX and verify its predictions."""

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto
from PIL import Image

from src.detection.hud_model import features, HudModel

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Sample:
    """One icon coverage grid with its original aspect ratio encoded in the vector."""

    image: str
    preset: str
    split: str
    vector: np.ndarray


def read_samples(directory: Path, classes: list[str]) -> list[Sample]:
    """Read labeled 6x4 grids. Reject invalid labels, unsafe paths and duplicate inputs."""
    samples = []
    seen = set()
    with (directory / "samples.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            name, preset, split = row["image"], row["preset"], row["split"]
            if split not in ("train", "check") or not (
                preset in classes or (split == "check" and preset == "unknown")
            ):
                raise ValueError(f"{name}: invalid split or preset")
            folder = (directory / "images").resolve()
            path = (folder / name).resolve()
            if path.parent != folder or path.suffix != ".pgm":
                raise ValueError(f"{name}: expected an image inside images/")
            aspect = float(row["aspect"])
            if not np.isfinite(aspect) or aspect <= 0:
                raise ValueError(f"{name}: invalid aspect ratio")
            with Image.open(path) as image:
                if image.mode != "L" or image.size != (6, 4):
                    raise ValueError(f"{name}: expected a grayscale 6x4 image")
                grid = np.rint(np.asarray(image, dtype=float).flatten() * 9 / 255) / 9
            vector = features(aspect, grid)
            if vector.tobytes() in seen:
                raise ValueError(f"{name}: duplicate measurement")
            seen.add(vector.tobytes())
            samples.append(Sample(name, preset, split, vector))
    if not any(s.split == "check" for s in samples):
        raise ValueError("Include at least one check example outside the training split.")
    return samples


def train(samples: list[Sample], classes: list[str]) -> onnx.ModelProto:
    """Fit one RBF kernel ridge output per preset and encode it for OpenCV DNN."""
    if not samples or any(sample.split != "train" for sample in samples):
        raise ValueError("Training requires only training examples.")
    # Regularized kernel regression with one target column per effect class.
    x = np.stack([sample.vector for sample in samples]).astype(np.float64)
    labels = [sample.preset for sample in samples]
    if set(labels) != set(classes):
        raise ValueError("Every configured class requires a training example.")
    targets = np.eye(len(classes))[[classes.index(y) for y in labels]]
    gamma = 0.8
    kernel = np.exp(-gamma * np.square(x[:, None] - x[None, :]).sum(axis=2))
    alpha = np.linalg.solve(kernel + 0.04 * np.eye(len(samples)), targets)

    # Encode -gamma * ||sample - center||² as a single affine layer. The last
    # input is the squared norm of the sample. No dynamic ONNX shapes needed.
    weight = gamma * np.column_stack((2 * x, -np.ones(len(x))))
    bias = -gamma * np.square(x).sum(axis=1)
    constants = [
        numpy_helper.from_array(a.astype(np.float32), name)
        for name, a in (("weight", weight), ("bias", bias), ("alpha", alpha))
    ]
    nodes = [
        helper.make_node("Gemm", ["input", "weight", "bias"], ["dist"], transB=1),
        helper.make_node("Exp", ["dist"], ["kernel"]),
        helper.make_node("MatMul", ["kernel", "alpha"], ["scores"]),
    ]
    graph = helper.make_graph(
        nodes,
        "HUD classifier",
        [helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 26])],
        [helper.make_tensor_value_info("scores", TensorProto.FLOAT, [1, len(classes)])],
        initializer=constants,
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(model)
    return model


def validate(path: Path, classes: list[dict[str, str]], samples: list[Sample]) -> None:
    """Exercise the actual runtime on both splits, including unknown icons."""
    model = HudModel(path, classes)
    for sample in samples:
        hit, score = model.classify(sample.vector)
        predicted = hit["preset"] if hit else "unknown"
        if predicted != sample.preset:
            raise ValueError(
                f"{sample.image}: expected {sample.preset}, got {predicted} ({score:.3f})"
            )


def build(game: str, check: bool) -> None:
    """Check a reproducible export or replace the archived model after validation."""
    if not game or not game.replace("_", "").isalnum() or game.startswith("_"):
        raise ValueError("Use a game folder name.")
    profile = ROOT / game
    classes = json.loads((profile / "profile.json").read_text(encoding="utf-8"))["hud"]["classes"]
    labels = [item["preset"] for item in classes]
    if len(set(labels)) != len(labels) or len(labels) < 2:
        raise ValueError("Expected distinct HUD effect classes.")
    samples = read_samples(profile, labels)
    training = [s for s in samples if s.split == "train"]
    model = train(training, labels)
    output = profile / "model.onnx"
    if check:
        if output.read_bytes() != model.SerializeToString():
            raise ValueError(
                f"Stale model. Run python -m training.experiments.kernel_ridge.train {game}"
            )
        validate(output, classes, samples)
    else:
        # A file created inside a private temporary directory retains that directory's
        # restrictive Windows permissions when moved. Stage beside the final model.
        candidate = profile / f".candidate-{uuid4().hex}.onnx"
        try:
            onnx.save(model, candidate)
            validate(candidate, classes, samples)
            candidate.replace(output)
        finally:
            candidate.unlink(missing_ok=True)
    print(
        f"{game}: {len(training)} training and {len(samples) - len(training)} check samples passed."
    )


def main() -> None:
    """Parse a game slug and optionally run a read-only model consistency check."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", help="Dataset directory name under this experiment")
    parser.add_argument("--check", action="store_true", help="Verify without replacing model.onnx")
    args = parser.parse_args()
    build(args.game, args.check)


if __name__ == "__main__":
    main()
