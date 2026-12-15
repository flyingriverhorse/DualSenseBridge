"""Build a static OpenCV-compatible classifier graph for both HUD and RGB models."""

import onnx
from onnx import TensorProto, helper, numpy_helper
from torch import nn


def classifier_graph(
    model: nn.Sequential, outputs: int, shape: tuple[int, int, int], *, title: str, input_name: str
) -> onnx.ModelProto:
    """Export the project's supported convolution blocks with one image per prediction."""
    initializers = []
    nodes = []
    source = input_name
    for i, layer in enumerate(model):
        inputs = [source]
        destination = f"layer{i}"
        if isinstance(layer, (nn.Conv2d, nn.Linear)):
            for name, tensor in layer.named_parameters():
                key = f"{destination}_{name}"
                initializers.append(numpy_helper.from_array(tensor.detach().cpu().numpy(), key))
                inputs.append(key)
        if isinstance(layer, nn.Conv2d):
            if (
                layer.kernel_size != (3, 3)
                or layer.padding != (1, 1)
                or layer.groups != 1
                or layer.dilation != (1, 1)
                or layer.padding_mode != "zeros"
            ):
                raise ValueError(f"Unsupported convolution {layer}")
            # Omit unit strides to preserve the original icon graph byte for byte.
            strides = None if layer.stride == (1, 1) else list(layer.stride)
            node = helper.make_node(
                "Conv",
                inputs,
                [destination],
                kernel_shape=[3, 3],
                pads=[1, 1, 1, 1],
                strides=strides,
            )
        elif isinstance(layer, nn.ReLU):
            node = helper.make_node("Relu", inputs, [destination])
        elif isinstance(layer, nn.AdaptiveAvgPool2d) and layer.output_size == 1:
            node = helper.make_node("GlobalAveragePool", inputs, [destination])
        elif isinstance(layer, nn.MaxPool2d) and layer.kernel_size == layer.stride == 2:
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
        title,
        [helper.make_tensor_value_info(input_name, TensorProto.FLOAT, [1, *shape])],
        [helper.make_tensor_value_info(source, TensorProto.FLOAT, [1, outputs])],
        initializer=initializers,
    )
    result = helper.make_model(net, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(result)
    return result
