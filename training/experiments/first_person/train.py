"""Train an RGB view classifier, verify its export and stage one game folder."""

from copy import deepcopy
import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import onnx
import torch
from torch import nn
from torch.nn import functional as F

from guide.starter.data import SPLITS, UNKNOWN
from training.onnx_graph import classifier_graph
from src.detection.scene_cnn import SceneModel, decode

from .data import Dataset, Sample, load

SEED = 704
BATCH = 32


def network(outputs: int) -> nn.Sequential:
    """Summarize local texture and color while tolerating small changes in position."""
    return nn.Sequential(
        nn.Conv2d(3, 12, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(12, 24, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.Conv2d(24, 32, 3, stride=2, padding=1),
        nn.ReLU(),
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Linear(32, outputs),
    )


def batch(rows: list[Sample], labels: list[str], device: str) -> tuple[torch.Tensor, torch.Tensor]:
    """Upload only a single batch to the selected device."""
    images = torch.from_numpy(np.stack([row.pixels for row in rows])).to(device)
    targets = torch.tensor([labels.index(row.label) for row in rows], device=device)
    return images, targets


def fit(data: Dataset, epochs: int, device: str, folder: Path) -> tuple[nn.Sequential, int]:
    """Select the checkpoint by validation loss without consulting the test split."""
    if epochs < 1:
        raise ValueError("Choose at least one epoch.")
    if device not in ("cpu", "cuda") or (device == "cuda" and not torch.cuda.is_available()):
        raise ValueError("Select CPU or install CUDA-enabled PyTorch with a compatible GPU.")
    torch.manual_seed(SEED)
    model = network(len(data.labels)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    train_rows, validation = data.rows("train"), data.rows("validation")
    counts = [sum(row.label == label for row in train_rows) for label in data.labels]
    weights = torch.tensor([1 / count for count in counts], device=device)
    best_epoch, best_loss, best = 0, float("inf"), None
    with (folder / "history.csv").open("w", newline="", encoding="utf-8") as output:
        history = csv.writer(output)
        history.writerow(["epoch", "train_loss", "validation_loss"])
        for epoch in range(1, epochs + 1):
            model.train()
            loss_sum = 0.0
            indices = torch.randperm(len(train_rows)).tolist()
            for start in range(0, len(train_rows), BATCH):
                rows = [train_rows[i] for i in indices[start : start + BATCH]]
                images, targets = batch(rows, data.labels, device)
                # Change brightness on training views only. Keep the original label and geometry.
                gain = 0.9 + 0.2 * torch.rand(len(rows), 1, 1, 1, device=device)
                optimizer.zero_grad(set_to_none=True)
                logits = model((images * gain).clamp(0, 1))
                loss = F.cross_entropy(logits, targets, weight=weights)
                loss.backward()
                optimizer.step()
                loss_sum += float(loss.detach()) * len(rows)
            model.eval()
            with torch.no_grad():
                total = 0.0
                for start in range(0, len(validation), BATCH):
                    x, y = batch(validation[start : start + BATCH], data.labels, device)
                    total += float(F.cross_entropy(model(x), y, reduction="sum"))
            validation_loss = total / len(validation)
            history.writerow([epoch, loss_sum / len(train_rows), validation_loss])
            if validation_loss < best_loss:
                best = deepcopy(model).cpu()
                best_loss, best_epoch = validation_loss, epoch
    if best is None:
        raise ValueError("Training produced no finite validation loss.")
    return best, best_epoch


def export(model: nn.Sequential, data: Dataset, path: Path) -> tuple[SceneModel, float]:
    """Check all validation logits and decisions with the app's actual OpenCV loader."""
    cfg = data.equipment
    rows = data.rows("validation")
    width, height = cfg.input_size
    graph = classifier_graph(
        model, len(data.labels), (3, height, width), title="First-person RGB CNN", input_name="rgb"
    )
    onnx.save(graph, path)
    live = SceneModel(path, cfg.input_size, len(cfg.classes), cfg.confidence)
    maximum = 0.0
    with torch.no_grad():
        for row in rows:
            expected = model(torch.from_numpy(row.pixels).unsqueeze(0))[0].numpy()
            actual = live.logits(row.crop(cfg.region))
            np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1e-4)
            maximum = max(maximum, float(np.max(np.abs(actual - expected))))
            args = (len(cfg.classes), cfg.confidence)
            if decode(expected, *args)[0] != decode(actual, *args)[0]:
                raise ValueError(f"{row.path.name} changed decision after ONNX export.")
    return live, maximum


def evaluate(model: SceneModel, data: Dataset, split: str) -> dict:
    """Count complete decisions, including false activations on unknown views."""
    matrix = {key: dict.fromkeys(data.labels, 0) for key in data.labels}
    mistakes = []
    rows = data.rows(split)
    for row in rows:
        index, _ = model.predict(row.crop(data.equipment.region))
        guess = UNKNOWN if index is None else data.labels[index]
        matrix[row.label][guess] += 1
        if guess != row.label:
            mistakes.append({"file": row.path.name, "expected": row.label, "predicted": guess})
    return {
        "accuracy": 1 - len(mistakes) / len(rows),
        "false_activations": sum(matrix[UNKNOWN].values()) - matrix[UNKNOWN][UNKNOWN],
        "confusion": matrix,
        "mistakes": mistakes,
    }


def train(project: Path, destination: Path, *, epochs: int, device: str) -> dict:
    """Write all artifacts to a fresh run directory. Never overwrite an installed profile."""
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"Choose a new run directory. Already exists: {destination}")
    data = load(project)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent, prefix="rgb-") as temp:
        run = Path(temp) / "run"
        game = run / data.config["game"]
        game.mkdir(parents=True)
        with (run / "samples.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["file", "session", "split", "label", "source_sha256", "input_sha256"])
            for row in data.examples:
                writer.writerow(
                    [
                        row.path.name,
                        row.session,
                        row.split,
                        row.label,
                        row.source_hash,
                        row.input_hash,
                    ]
                )
        best, epoch = fit(data, epochs, device, run)
        path = game / data.equipment.model
        live, error = export(best, data, path)
        report = {
            "seed": SEED,
            "device": device,
            "selected_epoch": epoch,
            "examples": {split: len(data.rows(split)) for split in SPLITS},
            "max_logit_error": error,
            "model_sha256": sha256(path.read_bytes()).hexdigest(),
            "validation": evaluate(live, data, "validation"),
            "test": evaluate(live, data, "test"),
        }
        detection = {"hud": {"enabled": False}, "equipment": data.equipment.as_dict()}
        if data.config.get("radial_menu"):
            detection["radial"] = {"enabled": True}
        profile = {
            "_exe": [data.config["exe"]],
            "preset": data.config["preset"],
            "detection": detection,
        }
        for file, payload in ((game / "profile.json", profile), (run / "metrics.json", report)):
            file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        run.rename(destination)
    return report
