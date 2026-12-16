"""Reproduce the archived open/closed menu run with its original settings."""

import argparse
from copy import deepcopy
import csv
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

from src.detection.scene_cnn import SceneModel, decode, prepare_rgb
from training.cli_paths import workspace_path
from training.experiments.first_person.data import read_crop
from training.onnx_graph import classifier_graph

from .data import Frame, LABELS, ROOT, load

SEED = 704
EPOCHS = 60
BATCH = 48


TASK = json.loads((ROOT / "models/training.json").read_text(encoding="utf-8"))["task"]
SIZE = tuple(TASK["size"])
REGION = tuple(TASK["region"])
THRESHOLD = TASK["confidence"]


def differences() -> nn.Conv2d:
    """Compare opposite neighbors across four directions and keep both polarities."""
    conv = nn.Conv2d(3, 8, 3, padding=1, bias=False)
    conv.requires_grad_(False)
    conv.weight.zero_()
    for i, (dy, dx) in enumerate(((0, 1), (1, 0), (1, 1), (1, -1))):
        conv.weight[2 * i, :, 1 + dy, 1 + dx] = 1.0
        conv.weight[2 * i, :, 1 - dy, 1 - dx] = -1.0
        conv.weight[2 * i + 1] = -conv.weight[2 * i]
    return conv


def network() -> nn.Sequential:
    """Keep the original initialization order so the archived seed still applies."""
    width, height = SIZE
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
        nn.Linear(24 * (width // 8) * (height // 8), len(LABELS)),
    )

    # The original comparison initialized RGB first, then replaced the input layer.
    model[0] = nn.Conv2d(8, 12, 3, padding=1)
    return nn.Sequential(differences(), nn.ReLU(), *model)


def inputs(frames: list[Frame], device: str) -> tuple[torch.Tensor, torch.Tensor]:
    """Build a compact tensor from one development split and require every class."""
    values = [r.menu for r in frames]
    for label in LABELS:
        if label not in values:
            raise ValueError(f"No {label} examples for the menu.")
    images = []
    for frame in frames:
        if sha256(frame.path.read_bytes()).hexdigest() != frame.sha256:
            raise ValueError(f"Image changed: {frame.path.name}")
        images.append(prepare_rgb(read_crop(frame.path, REGION), SIZE))
    labels = torch.tensor([LABELS.index(v) for v in values], device=device)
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


def augment(x: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    """Vary the framing and exposure of training images, including cut-off menus."""
    n = len(x)
    device = x.device
    x = flat_negatives(x, labels == 1)
    params = torch.rand(n, 5, device=device)
    transform = x.new_zeros((n, 2, 3))
    scale = 0.82 + 0.36 * params[:, 0]
    transform[:, 0, 0] = scale
    transform[:, 1, 1] = scale
    transform[:, 0, 2] = 0.40 * (params[:, 1] - 0.5)
    transform[:, 1, 2] = 0.48 * (params[:, 2] - 0.5)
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
    low = F.avg_pool2d(moved, 2)
    soft = F.interpolate(low, size=list(x.shape[-2:]), mode="bilinear", align_corners=False)
    moved = torch.where(torch.rand(n, 1, 1, 1, device=device) < 0.2, soft, moved)
    gain = (0.68 + 0.64 * params[:, 3]).view(-1, 1, 1, 1)
    offset = (0.13 * (params[:, 4] - 0.5)).view(-1, 1, 1, 1)
    return (gain * moved + offset).clamp(0, 1)


def verify(model: nn.Sequential, path: Path, frames: list[Frame]) -> dict:
    """Compare PyTorch and OpenCV on each original validation crop."""
    live = SceneModel(path, SIZE, 1, THRESHOLD)
    largest = 0.0
    outcomes = {label: dict.fromkeys(LABELS, 0) for label in LABELS}
    with torch.no_grad():
        for row in frames:
            image = read_crop(row.path, REGION)
            array = prepare_rgb(image, SIZE)
            expected = model(torch.from_numpy(array)[None])[0].numpy()
            actual = live.logits(image)
            np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-4)
            largest = max(largest, float(np.max(np.abs(actual - expected))))
            args = (len(LABELS) - 1, THRESHOLD)
            if decode(actual, *args)[0] != decode(expected, *args)[0]:
                raise ValueError(f"ONNX decision changed for {row.path.name}")
            label, _ = live.predict(image)
            outcomes[row.menu][LABELS[0 if label == 0 else 1]] += 1
    return {
        "max_logit_error": largest,
        "validation": outcomes,
        "model_sha256": sha256(path.read_bytes()).hexdigest(),
    }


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


def train(frames: list[Frame], output: Path, device: str, *, epochs: int = EPOCHS) -> dict:
    """Recreate only the retained menu run and keep the original export untouched."""
    if output.exists():
        raise FileExistsError(output)
    if epochs < 1:
        raise ValueError("At least one epoch is required.")
    configure_device(device)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        run = Path(temp) / "run"
        folder = run / "models"
        folder.mkdir(parents=True)
        result = fit(frames, folder, device, epochs)
        meta = {
            "game": "red_dead_redemption_2",
            "seed": SEED,
            "epochs": epochs,
            "device": device,
            "hardware": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
            "torch": str(torch.__version__),
            "opencv": cv2.__version__,
            "task": TASK,
            **result,
            "partial": True,
        }
        (folder / "training.json").write_text(
            json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        run.rename(output)
    return meta


def fit(frames: list[Frame], folder: Path, device: str, epochs: int) -> dict:
    """Balance the training classes and select the epoch with the lowest validation loss."""
    torch.manual_seed(SEED)
    train = [f for f in frames if f.split == "train"]
    val = [f for f in frames if f.split == "validation"]
    x, y = inputs(train, device)
    vx, vy = inputs(val, device)
    model = network().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002)
    weights = 1.0 / torch.bincount(y).float()
    vweights = 1.0 / torch.bincount(vy).float()
    best = None
    lowest = float("inf")
    selected = 0
    history = folder.parent / "csv"
    history.mkdir(exist_ok=True)
    with (history / "menu.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["epoch", "train_loss", "validation_loss"])
        for epoch in range(1, epochs + 1):
            model.train()
            losses = []
            # Reuse rare examples with fresh jitter. Validation and test stay untouched.
            chosen = torch.multinomial(weights[y], 4 * len(y), replacement=True)
            for batch in chosen.split(BATCH):
                optimizer.zero_grad(set_to_none=True)
                output = model(augment(x[batch], y[batch]))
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
    width, height = SIZE
    graph = classifier_graph(best, len(LABELS), (3, height, width), title="menu", input_name="rgb")
    path = folder / "menu.onnx"
    onnx.save(graph, path)
    return {
        "examples": {"train": len(train), "validation": len(val)},
        "selected_epoch": selected,
        **verify(best, path, val),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument(
        "--output",
        required=True,
        help="New folder under the current directory",
    )
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(2)
    output = workspace_path(parser, args.output)
    result = train(load(), output, args.device)
    print("Selected epoch", result["selected_epoch"])
    print("Model SHA-256", result["model_sha256"])
