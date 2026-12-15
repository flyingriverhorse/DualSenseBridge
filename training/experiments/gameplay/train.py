"""Fit five small RGB CNNs on development frames and validate their ONNX exports."""

import argparse
from copy import deepcopy
import csv
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import onnx
import torch
from torch import nn
from torch.nn import functional as F

from src.detection.scene_cnn import decode, prepare_rgb
from training.onnx_graph import classifier_graph

from .data import GAMES, Frame, load
from .replay import create_profile
from .tasks import Task, selected, tasks
from .selection import rank, variants

SEED = 704
EPOCHS = 60
BATCH = 48


def differences(with_rgb: bool) -> nn.Conv2d:
    """Compare opposite neighbors across four directions and keep both polarities."""
    conv = nn.Conv2d(3, 11 if with_rgb else 8, 3, padding=1, bias=False)
    conv.requires_grad_(False)
    conv.weight.zero_()
    for i, (dy, dx) in enumerate(((0, 1), (1, 0), (1, 1), (1, -1))):
        conv.weight[2 * i, :, 1 + dy, 1 + dx] = 1.0
        conv.weight[2 * i, :, 1 - dy, 1 - dx] = -1.0
        conv.weight[2 * i + 1] = -conv.weight[2 * i]
    if with_rgb:
        for i in range(3):
            conv.weight[8 + i, i, 1, 1] = 0.5
    return conv


def network(job: Task) -> nn.Sequential:
    """Preserve coarse spatial layout, including hands and the rim of a menu."""
    width, height = job.size
    model = nn.Sequential(
        nn.Conv2d(3, 12, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(12, 20, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(20, 24, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Flatten(),
        nn.Linear(24 * (width // 8) * (height // 8), len(job.labels)),
    )

    if job.features == "rgb":
        return model
    # Keep identical initial weights in the shared layers for each comparison.
    with_rgb = job.features == "hybrid"
    model[0] = nn.Conv2d(11 if with_rgb else 8, 12, 3, padding=1)
    return nn.Sequential(differences(with_rgb), nn.ReLU(), *model)


def inputs(job: Task, frames: list[Frame], device: str) -> tuple[torch.Tensor, torch.Tensor]:
    """Build a compact tensor from one development split and require every class."""
    values = [job.label(r) for r in frames]
    for label in job.labels:
        if label not in values:
            raise ValueError(f"No {label} examples for {job.name}.")
    images = []
    for frame in frames:
        if sha256(frame.path.read_bytes()).hexdigest() != frame.sha256:
            raise ValueError(f"Image changed: {frame.path.name}")
        images.append(prepare_rgb(job.crop(frame), job.size))
    labels = torch.tensor([job.labels.index(v) for v in values], device=device)
    return torch.from_numpy(np.stack(images)).to(device), labels


def flat_negatives(x: torch.Tensor, fallback: torch.Tensor) -> torch.Tensor:
    """Include blank panels and thin dividers as counterexamples for pause overlays."""
    n, _, height, width = x.shape
    r = torch.rand(n, 6, 1, 1, device=x.device)
    background = r[:, 0:1].square()
    u = torch.arange(width, device=x.device) / width
    v = torch.arange(height, device=x.device).view(height, 1) / height
    stripe = ((u - r[:, 1:2]).abs() < 0.018) | ((v - r[:, 2:3]).abs() < 0.02)
    panel = torch.where(stripe & (r[:, 3:4] < 0.6), r[:, 4:5], background)
    use = fallback.view(-1, 1, 1, 1) & (r[:, 5:6] < 0.22)
    return torch.where(use, panel, x)


def augment(
    x: torch.Tensor, job: Task, labels: torch.Tensor, *, partial: bool = False
) -> torch.Tensor:
    """Jitter exposure and framing on the training batch only. Never mirror the HUD."""
    n = len(x)
    device = x.device
    if job.layout_jitter:
        x = flat_negatives(x, labels == len(job.labels) - 1)
    if job.features == "hybrid":
        x = x.clamp(1e-5, 1) ** (0.55 + 1.30 * torch.rand(n, 1, 1, 1, device=device))
    params = torch.rand(n, 5, device=device)
    zoom = 0.94 + 0.12 * params[:, 0]
    transform = x.new_zeros((n, 2, 3))
    transform[:, 0, 0] = zoom
    transform[:, 1, 1] = zoom
    transform[:, :, 2] = 0.12 * (params[:, 1:3] - 0.5)
    if job.layout_jitter:
        scale = 0.82 + 0.36 * params[:, 0]
        transform[:, 0, 0] = scale
        transform[:, 1, 1] = scale
        # Affine grid coordinates span -1 to 1. Cover 10% horizontal and up
        # to 20% vertical movement while preserving the original orientation.
        transform[:, 0, 2] = 0.40 * (params[:, 1] - 0.5)
        transform[:, 1, 2] = (0.80 if job.name == "hud" else 0.48) * (params[:, 2] - 0.5)
    if partial:
        # A partial window can lose more of one side than the other. Keep
        # half the original views and vary the two dimensions independently.
        height, choose = torch.rand(2, n, device=device)
        mask = choose < 0.5
        transform[:, 0, 0] = torch.where(mask, 0.65 + 0.35 * params[:, 0], transform[:, 0, 0])
        transform[:, 1, 1] = torch.where(mask, 0.74 + 0.26 * height, transform[:, 1, 1])
        transform[:, 0, 2] = torch.where(mask, 0.76 * (params[:, 1] - 0.5), transform[:, 0, 2])
        transform[:, 1, 2] = torch.where(mask, 0.50 * (params[:, 2] - 0.5), transform[:, 1, 2])
    grid = F.affine_grid(transform, list(x.size()), align_corners=False)
    moved = F.grid_sample(x, grid, padding_mode="border", align_corners=False)
    if job.layout_jitter:
        low = F.avg_pool2d(moved, 2)
        soft = F.interpolate(low, size=list(x.shape[-2:]), mode="bilinear", align_corners=False)
        moved = torch.where(torch.rand(n, 1, 1, 1, device=device) < 0.2, soft, moved)
    gain = (0.68 + 0.64 * params[:, 3]).view(-1, 1, 1, 1)
    offset = (0.13 * (params[:, 4] - 0.5)).view(-1, 1, 1, 1)
    return (gain * moved + offset).clamp(0, 1)


def verify(model: nn.Sequential, job: Task, path: Path, frames: list[Frame]) -> dict:
    """Compare PyTorch and OpenCV on each original validation crop."""
    live = job.model(path.parent)
    largest = 0.0
    outcomes = {label: dict.fromkeys(job.labels, 0) for label in job.labels}
    with torch.no_grad():
        for row in frames:
            image = job.crop(row)
            array = prepare_rgb(image, job.size)
            expected = model(torch.from_numpy(array)[None])[0].numpy()
            actual = live.logits(image)
            np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-4)
            largest = max(largest, float(np.max(np.abs(actual - expected))))
            args = (len(job.labels) - 1, job.confidence)
            if decode(actual, *args)[0] != decode(expected, *args)[0]:
                raise ValueError(f"ONNX decision changed for {row.path.name}")
            label, _ = job.predict(live, image)
            outcomes[job.label(row)][label] += 1
    return {
        "max_logit_error": largest,
        "validation": outcomes,
        "model_sha256": sha256(path.read_bytes()).hexdigest(),
    }


def fit(
    job: Task,
    frames: list[Frame],
    folder: Path,
    device: str,
    epochs: int,
    *,
    fixed_threshold: bool = False,
    partial: bool = False,
) -> dict:
    """Balance training classes and select an epoch using mean per-class validation loss."""
    if epochs < 1:
        raise ValueError("At least one epoch is required.")
    torch.manual_seed(SEED)
    train = [f for f in frames if f.split == "train"]
    val = [f for f in frames if f.split == "validation"]
    x, y = inputs(job, train, device)
    vx, vy = inputs(job, val, device)
    model = network(job).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002)
    weights = 1.0 / torch.bincount(y).float()
    vweights = 1.0 / torch.bincount(vy).float()
    best = None
    lowest = float("inf")
    selected = 0
    history = folder / "csv"
    history.mkdir(exist_ok=True)
    with (history / f"{job.name}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["epoch", "train_loss", "validation_loss"])
        for epoch in range(1, epochs + 1):
            model.train()
            losses = []
            # Reuse rare examples with fresh jitter. Validation and test stay untouched.
            chosen = torch.multinomial(weights[y], 4 * len(y), replacement=True)
            for batch in chosen.split(BATCH):
                optimizer.zero_grad(set_to_none=True)
                output = model(augment(x[batch], job, y[batch], partial=partial))
                loss = F.cross_entropy(output, y[batch])
                loss.backward()
                optimizer.step()
                losses.append(loss.detach() * len(batch))
            model.eval()
            with torch.no_grad():
                error = float(F.cross_entropy(model(vx), vy, weight=vweights))
                train_loss = float(torch.stack(losses).sum() / len(chosen))
            writer.writerow([epoch, train_loss, error])
            if error < lowest:
                selected = epoch
                lowest = error
                best = deepcopy(model).cpu()
    if best is None:
        raise ValueError("No finite validation loss.")
    width, height = job.size
    graph = classifier_graph(
        best, len(job.labels), (3, height, width), title=job.name, input_name="rgb"
    )
    path = folder / f"{job.name}.onnx"
    onnx.save(graph, path)
    scores = rank(job, job.model(folder), val)
    candidates = [s for s in scores if not fixed_threshold or s["confidence"] == job.confidence]
    if not candidates:
        raise ValueError("The fixed threshold must be one of the recorded validation thresholds.")
    winner = min(candidates, key=lambda r: r["cost"])
    selected_job = replace(job, confidence=winner["confidence"])
    return {
        "task": asdict(selected_job),
        "scores": scores,
        "cost": winner["cost"],
        "examples": {"train": len(train), "validation": len(val)},
        "selected_epoch": selected,
        **verify(best, selected_job, path, val),
    }


def compare(base: Task, rows: list[Frame], folder: Path, device: str, epochs: int) -> dict:
    """Keep the best validation candidate and a CSV of all development comparisons."""
    best = None
    (folder / "csv").mkdir(exist_ok=True)
    for job in variants(base):
        with TemporaryDirectory(dir=folder) as temp:
            path = Path(temp)
            result = fit(job, rows, path, device, epochs)
            scores = result.pop("scores")
            with (folder / "csv/selection.csv").open("a", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=list(scores[0]), lineterminator="\n")
                if out.tell() == 0:
                    writer.writeheader()
                writer.writerows(scores)
            if best is None or result["cost"] < best["cost"]:
                best = result
                for file in (Path(job.name + ".onnx"), Path(f"csv/{job.name}.csv")):
                    (path / file).replace(folder / file)
    if best is None:
        raise ValueError(f"No candidates for {base.name}")
    return best


def configure_device(device: str) -> None:
    """Keep the original runs and their controlled follow-up experiments deterministic."""
    if device == "cuda":
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        if not torch.cuda.is_available():
            raise ValueError("CUDA is unavailable. Use --device cpu or a CUDA build of PyTorch.")
        torch.backends.cudnn.allow_tf32 = False
    elif device != "cpu":
        raise ValueError(f"Unrecognized device {device}")
    torch.use_deterministic_algorithms(True)


def train(
    game: str, output: Path, device: str, epochs: int, *, layout_jitter: bool = False
) -> None:
    """Produce a fresh run without overwriting a staged model or personal profile."""
    if output.exists():
        raise FileExistsError(f"Choose a fresh location: {output}")
    configure_device(device)
    rows = load(game)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        run = Path(temp) / "models"
        run.mkdir()
        results = {}
        for job in tasks(game, layout_jitter=layout_jitter):
            report = compare(job, rows, run, device, epochs)
            results[job.name] = report
            print(game, job.name, report["selected_epoch"], report["validation"], flush=True)
        meta = {
            "game": game,
            "seed": SEED,
            "epochs": epochs,
            "device": device,
            "hardware": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
            "torch": str(torch.__version__),
            "opencv": cv2.__version__,
            "results": results,
        }
        (run / "training.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        profile = create_profile(game, selected(game, run))
        (run / "profile.json").write_text(
            json.dumps(profile, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        run.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--output", type=Path, required=True, help="Fresh directory under build/")
    parser.add_argument("--game", choices=GAMES)
    parser.add_argument(
        "--layout-jitter", action="store_true", help="Stress prompt and menu positions"
    )
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(2)
    for game in [args.game] if args.game else GAMES:
        train(
            game,
            args.output / game / "models",
            args.device,
            args.epochs,
            layout_jitter=args.layout_jitter,
        )
