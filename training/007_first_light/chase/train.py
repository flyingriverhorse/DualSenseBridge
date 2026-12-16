"""Train the 007 chase camera CNN from background and chase images and verify the ONNX export."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import onnx
import torch
from torch import nn
from torch.nn import functional as F

from src.detection.driving import ChaseModel
from training.cli_paths import workspace_path
from training.onnx_graph import classifier_graph


def samples(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    views, labels = [], []
    for label, name in enumerate(("background", "chase")):
        group = folder / name
        if group.resolve().parent != folder.resolve():
            raise ValueError(f"Keep {name} inside the training folder")
        for path in sorted(group.iterdir()):
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            if path.resolve().parent != group.resolve():
                raise ValueError(f"Keep {path.name} inside {name}")
            frame = cv2.imread(str(path))
            if frame is None:
                raise ValueError(f"Cannot read {path}")
            h, w = frame.shape[:2]
            side = min(w, h)
            x, y = (w - side) // 2, (h - side) // 2
            view = cv2.resize(
                frame[y : y + side, x : x + side], (96, 96), interpolation=cv2.INTER_AREA
            )
            views.append(cv2.cvtColor(view, cv2.COLOR_BGR2GRAY))
            labels.append(label)
        if label not in labels:
            raise ValueError(f"Provide at least one {name} image")
    return np.stack(views), np.array(labels)


def normalize(x: torch.Tensor) -> torch.Tensor:
    centered = x - x.mean((2, 3), keepdim=True)
    # Match the population standard deviation used by the desktop classifier.
    scale = torch.std(x, dim=(2, 3), correction=0, keepdim=True)
    return (centered / (scale + 10)).clamp(-3, 3)


def augment(x: torch.Tensor) -> torch.Tensor:
    n = len(x)
    matrix = torch.eye(2, 3, device=x.device).repeat(n, 1, 1)
    scale = torch.empty(n, device=x.device).uniform_(0.92, 1.08)
    matrix[:, 0, 0] = scale * torch.sign(torch.rand(n, device=x.device) - 0.5)
    matrix[:, 1, 1] = scale
    matrix[:, :, 2].uniform_(-0.06, 0.06)
    grid = F.affine_grid(matrix, list(x.shape), align_corners=False)
    x = F.grid_sample(x, grid, padding_mode="border", align_corners=False)
    return normalize(x + torch.randn_like(x) * 3)


def train(folder: Path, destination: Path, epochs: int, device: str = "cpu") -> Path:
    if epochs < 1:
        raise ValueError("Choose at least one epoch")
    if destination.exists():
        raise FileExistsError(f"Choose a fresh run directory: {destination}")
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA is unavailable. Use CPU or install PyTorch with CUDA support.")
    views, labels = samples(folder)
    torch.manual_seed(704)
    model = nn.Sequential(
        nn.Conv2d(1, 12, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(12, 24, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.Conv2d(24, 32, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.Conv2d(32, 32, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.Flatten(),
        nn.Linear(32 * 3 * 3, 2),
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002)
    pixels = torch.from_numpy(views)[:, None]
    targets = torch.from_numpy(labels).long()
    for _ in range(epochs):
        for batch in torch.randperm(len(labels)).split(64):
            x = augment(pixels[batch].to(device).float())
            optimizer.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(x), targets[batch].to(device))
            loss.backward()
            optimizer.step()

    model.cpu().eval()
    graph = classifier_graph(model, 2, (1, 96, 96), title="Chase view", input_name="view")
    destination.mkdir(parents=True)
    path = destination / "chase.onnx"
    onnx.save(graph, path)
    detector = ChaseModel(path)
    with torch.no_grad():
        for k in (0, len(views) - 1):
            expected = model(normalize(pixels[k : k + 1].float())).softmax(1)[0, 1].item()
            score = detector.score(cv2.cvtColor(views[k], cv2.COLOR_GRAY2RGB))
            np.testing.assert_allclose(score, expected, rtol=0.0, atol=1e-4)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("destination")
    parser.add_argument("--epochs", type=int, default=36)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    try:
        source = workspace_path(parser, args.folder)
        output = workspace_path(parser, args.destination)
        print(train(source, output, args.epochs, args.device))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
