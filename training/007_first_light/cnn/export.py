"""Represent the trained layers directly in ONNX for OpenCV DNN, without a Python runtime."""

from pathlib import Path
from uuid import uuid4

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
import torch
from torch import nn

from src.detection.hud_cnn import CnnModel, HEIGHT, WIDTH, decode

from .data import ROOT, Record, configuration, read_grid


def graph(model: nn.Sequential, outputs: int) -> onnx.ModelProto:
    """Serialize a supported sequence of conv blocks and a linear head as a static graph."""
    initializers = []
    nodes = []
    source = "grid"
    for i, layer in enumerate(model):
        inputs = [source]
        destination = f"layer{i}"
        if isinstance(layer, (nn.Conv2d, nn.Linear)):
            for name, tensor in layer.named_parameters():
                key = f"{destination}_{name}"
                initializers.append(numpy_helper.from_array(tensor.detach().cpu().numpy(), key))
                inputs.append(key)
        if isinstance(layer, nn.Conv2d):
            node = helper.make_node(
                "Conv", inputs, [destination], kernel_shape=[3, 3], pads=[1, 1, 1, 1]
            )
        elif isinstance(layer, nn.ReLU):
            node = helper.make_node("Relu", inputs, [destination])
        elif isinstance(layer, nn.MaxPool2d):
            node = helper.make_node(
                "MaxPool", inputs, [destination], kernel_shape=[2, 2], strides=[2, 2]
            )
        elif isinstance(layer, nn.Flatten):
            node = helper.make_node("Flatten", inputs, [destination], axis=1)
        elif isinstance(layer, nn.Linear):
            node = helper.make_node("Gemm", inputs, [destination], transB=1)
        else:
            raise ValueError(f"Unsupported export layer {layer}")
        nodes.append(node)
        source = destination
    net = helper.make_graph(
        nodes,
        "007 First Light HUD CNN",
        [helper.make_tensor_value_info("grid", TensorProto.FLOAT, [1, 1, HEIGHT, WIDTH])],
        [helper.make_tensor_value_info(source, TensorProto.FLOAT, [1, outputs])],
        initializer=initializers,
    )
    result = helper.make_model(net, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(result)
    return result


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
