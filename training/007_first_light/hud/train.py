"""Fit the 007 icon CNN on CPU or CUDA and verify the ONNX export on validation only."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from src.detection.hud_cnn import HEIGHT, WIDTH, decode

from .data import ROOT, Record, configuration, read_grid, read_records
from .evaluate import summarize
from .export import export

SEED = 704
EPOCHS = 60
BATCH_SIZE = 32
LEARNING_RATE = 0.002


class CudaUnavailable(RuntimeError):
    """The selected Python environment has no usable NVIDIA device."""


def training_device(name: str) -> torch.device:
    """Require a working CUDA build when requested and keep CPU runs independent of it."""
    if name == "cuda":
        # Deterministic CUDA matrix operations need this before the first cuBLAS call.
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        if not torch.cuda.is_available():
            raise CudaUnavailable(
                "CUDA is unavailable. Check nvidia-smi and install requirements-cuda.txt "
                "in a separate environment, or choose --device cpu."
            )
        torch.backends.cudnn.allow_tf32 = False
    elif name != "cpu":
        raise ValueError(f"Unsupported training device: {name}")
    return torch.device(name)


def destination_for(device: str, control: bool) -> Path:
    """Keep GPU runs and controls separate from the CPU model shipped with the profile."""
    experiments = ROOT.parent / "experiments"
    if device == "cuda":
        return experiments / ("cuda_no_augmentation" if control else "cuda")
    return experiments / "no_augmentation" if control else ROOT


def network(outputs: int) -> nn.Sequential:
    """Return three 3 × 3 convolution blocks, reducing 20 × 40 pixels to 2 × 5 features."""
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(16, 24, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Flatten(),
        nn.Linear(24 * (HEIGHT // 8) * (WIDTH // 8), outputs),
    )


def tensors(rows: list[Record], labels: list[str]) -> tuple[torch.Tensor, torch.Tensor]:
    """Turn validated PGM bytes into channel-first floats, preserving the manifest order."""
    images = np.stack([read_grid(ROOT, row) for row in rows])
    targets = torch.tensor([labels.index(row.label) for row in rows], dtype=torch.long)
    return torch.from_numpy(images).float().unsqueeze(1) / 255.0, targets


def jitter(batch: torch.Tensor, generator: torch.Generator) -> torch.Tensor:
    """Translate by at most one pixel with zero padding and vary foreground brightness."""
    offsets = torch.randint(0, 3, (len(batch), 2), generator=generator).tolist()
    padded = F.pad(batch, (1, 1, 1, 1))
    shifted = torch.stack(
        [sample[:, y : y + HEIGHT, x : x + WIDTH] for sample, (y, x) in zip(padded, offsets)]
    )
    return shifted * (0.85 + 0.15 * torch.rand((len(batch), 1, 1, 1), generator=generator))


def fit(
    training: list[Record],
    validation: list[Record],
    *,
    epochs: int = EPOCHS,
    augment: bool = True,
    device: str = "cpu",
) -> tuple[nn.Sequential, dict]:
    """Update weights on training inputs and select a checkpoint on validation macro F1."""
    for rows, split in [(training, "train"), (validation, "validation")]:
        if not rows or any(r.split != split for r in rows):
            raise ValueError(f"Expected only the {split} split.")
    if epochs < 1:
        raise ValueError("At least one epoch is required.")
    _, labels = configuration(ROOT)
    target = training_device(device)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    sampler = torch.Generator().manual_seed(SEED + 1)
    transforms = torch.Generator().manual_seed(SEED + 2)
    x, y = tensors(training, labels)
    vx, vy = tensors(validation, labels)
    vx, vy = vx.to(target), vy.to(target)
    counts = torch.bincount(y, minlength=len(labels))
    if (counts == 0).any():
        raise ValueError("Every output requires a training example.")
    weights = 1.0 / counts[y].float()
    model = network(len(labels)).to(target)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    best = (-1.0, float("-inf"))
    best_epoch = 0
    selected = deepcopy(model)
    history = []
    for epoch in range(1, epochs + 1):
        model.train()
        order = torch.multinomial(weights, len(training), replacement=True, generator=sampler)
        total_loss = 0.0
        for indices in order.split(BATCH_SIZE):
            batch = x[indices]
            if augment:
                batch = jitter(batch, transforms)
            optimizer.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(batch.to(target)), y[indices].to(target))
            loss.backward()
            optimizer.step()
            total_loss += float(loss.detach()) * len(indices)
        model.eval()
        with torch.no_grad():
            logits = model(vx)
            val_loss = float(F.cross_entropy(logits, vy))
            decisions = []
            for row in logits.cpu().numpy():
                index, _ = decode(row, len(labels) - 1)
                decisions.append(len(labels) - 1 if index is None else index)
            report = summarize(vy.tolist(), decisions, labels)
        ranking = (report["macro_f1"], -val_loss)
        if ranking > best:
            selected = deepcopy(model)
            best_epoch = epoch
            best = ranking
        history.append(
            {
                "epoch": epoch,
                "train_loss": round(total_loss / len(training), 6),
                "validation_loss": round(val_loss, 6),
                "validation_macro_f1": report["macro_f1"],
                "validation_accuracy": report["accuracy"],
            }
        )
    metadata = {}
    if target.type == "cuda":
        metadata = {
            "device": target.type,
            "cuda": str(torch.version.cuda),
            "gpu_name": torch.cuda.get_device_name(target),
        }
    return selected, {
        **metadata,
        "seed": SEED,
        "torch": str(torch.__version__),
        "batch_size": BATCH_SIZE,
        "optimizer": "AdamW",
        "learning_rate": LEARNING_RATE,
        "weight_decay": 0.01,
        "augmentation": augment,
        "parameters": sum(p.numel() for p in selected.parameters()),
        "training_count": len(training),
        "validation_count": len(validation),
        "best_epoch": best_epoch,
        "epochs": history,
    }


def build(destination: Path, *, augment: bool, device: str = "cpu") -> dict:
    """Train one run and leave test evaluation and app installation as separate operations."""
    rows = read_records(ROOT)
    training = [r for r in rows if r.split == "train"]
    validation = [r for r in rows if r.split == "validation"]
    selected, history = fit(training, validation, augment=augment, device=device)
    path = destination / "model.onnx"
    error = export(selected, validation, path)
    history["opencv_max_absolute_error"] = error
    history["model_sha256"] = sha256(path.read_bytes()).hexdigest()
    (destination / "history.json").write_text(
        json.dumps(history, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        destination, history["epochs"][history["best_epoch"] - 1], f"max export error {error:.8g}"
    )
    return history


def main() -> None:
    """Select the main run or the archived control with identical sampling and no jitter."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--device",
        choices=("cpu", "cuda"),
        default="cpu",
        help="Train on CPU (default) or an NVIDIA GPU",
    )
    parser.add_argument(
        "--control", action="store_true", help="Save an unaugmented control under experiments/"
    )
    args = parser.parse_args()
    destination = destination_for(args.device, args.control)
    try:
        build(destination, augment=not args.control, device=args.device)
    except CudaUnavailable as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
