"""Represent the trained layers directly in ONNX for OpenCV DNN, without a Python runtime."""

from pathlib import Path
from uuid import uuid4

import numpy as np
import onnx
import torch
from torch import nn

from training.onnx_graph import classifier_graph
from src.detection.hud_cnn import CnnModel, HEIGHT, WIDTH, decode

from .data import ROOT, Record, configuration, read_grid


def graph(model: nn.Sequential, outputs: int) -> onnx.ModelProto:
    """Preserve the deployed icon model's input name, shape and layer order."""
    return classifier_graph(
        model, outputs, (1, HEIGHT, WIDTH), title="007 First Light HUD CNN", input_name="grid"
    )


def export(model: nn.Sequential, validation: list[Record], destination: Path) -> float:
    """Reject an export before publishing it if any validation logit or decision changes."""
    if not validation or any(row.split != "validation" for row in validation):
        raise ValueError("Check export only on the validation split.")
    hud, labels = configuration(ROOT)
    count = len(labels) - 1
    model.eval()
    grids = np.stack([read_grid(ROOT, row) for row in validation])
    with torch.no_grad():
        inputs = torch.from_numpy(grids).float().unsqueeze(1) / 255.0
        reference = model(inputs.to(next(model.parameters()).device)).cpu().numpy()
    destination.parent.mkdir(exist_ok=True, parents=True)
    temp = destination.with_name(f".{uuid4().hex}.onnx")
    try:
        onnx.save(graph(model, len(labels)), temp)
        opencv = CnnModel(temp, hud["classes"])
        actual = np.stack([opencv.logits(grid) for grid in grids])
        np.testing.assert_allclose(actual, reference, atol=1e-4, rtol=0.0)
        if any(decode(a, count)[0] != decode(b, count)[0] for a, b in zip(actual, reference)):
            raise ValueError("OpenCV and PyTorch made different decisions.")
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)
    return float(np.abs(actual - reference).max())
