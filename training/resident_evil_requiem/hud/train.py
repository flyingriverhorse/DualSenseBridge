"""Fit the equipped weapon CNN from reviewed edge maps and export for OpenCV."""

import argparse
from pathlib import Path

import numpy as np
import onnx
import torch
from torch import nn

from src.detection.hud_cnn import HEIGHT, WIDTH
from training.cli_paths import workspace_path
from training.onnx_graph import classifier_graph


def train(data: Path, output: Path, epochs: int = 24) -> None:
    """Keep practice exports separate from the profile and include a rejection class."""
    torch.manual_seed(9401)
    torch.set_num_threads(3)
    with np.load(data, allow_pickle=False) as archive:
        x = torch.from_numpy(archive["grids"]).float().unsqueeze(1) / 255
        y = torch.from_numpy(archive["labels"]).long()
        outputs = len(archive["names"]) + 1
    network = nn.Sequential(
        nn.Conv2d(1, 12, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(12, 24, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(24, 32, 3, padding=1),
        nn.ReLU(),
        nn.Flatten(),
        nn.Linear(32 * 5 * 10, outputs),
    )
    optimizer = torch.optim.AdamW(network.parameters(), lr=0.002)
    loss_fn = nn.CrossEntropyLoss()
    for epoch in range(epochs):
        hits = 0
        for indices in torch.randperm(len(x)).split(64):
            batch = x[indices]
            contrast = 0.7 + torch.rand(len(indices), 1, 1, 1) * 0.6
            batch = (batch * contrast + 0.025 * torch.randn_like(batch)).clamp(0, 1)
            scores = network(batch)
            loss = loss_fn(scores, y[indices])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            hits += int((scores.argmax(1) == y[indices]).sum())
        if (epoch + 1) % 4 == 0:
            print(f"Epoch {epoch + 1}, training accuracy {hits / len(x):.2%}", flush=True)
    graph = classifier_graph(
        network.eval(), outputs, (1, HEIGHT, WIDTH), title="Requiem HUD", input_name="icon"
    )
    output.mkdir(parents=True, exist_ok=False)
    onnx.save(graph, output / "model.onnx")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    parser.add_argument("--data", default=str(Path(__file__).with_name("review.npz")))
    args = parser.parse_args(argv)
    output = workspace_path(parser, args.output)
    data = workspace_path(parser, args.data)
    if output.exists():
        parser.error("Choose a new directory for the trained model.")
    train(data, output)


if __name__ == "__main__":
    main()
