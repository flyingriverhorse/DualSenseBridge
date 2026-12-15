"""RGB first-person classification shared by the desktop and offline evaluation."""

from pathlib import Path

import cv2
import numpy as np


def prepare_rgb(image, size: tuple[int, int]) -> np.ndarray:
    """Resize the selected game area to a C x H x W RGB tensor in [0, 1]."""
    pixels = cv2.resize(np.asarray(image.convert("RGB")), size, interpolation=cv2.INTER_AREA)
    return np.ascontiguousarray(pixels.transpose(2, 0, 1), dtype=np.float32) / 255.0


def decode(logits: np.ndarray, count: int, confidence: float) -> tuple[int | None, float]:
    """The final class always means unknown. Reject badly shaped and non-finite output."""
    if logits.shape != (count + 1,) or not np.isfinite(logits).all():
        raise ValueError("RGB model outputs disagree with the configured class list.")
    scores = np.exp(logits - logits.max())
    scores /= scores.sum()
    best = int(scores.argmax())
    if best == count:
        return None, float(scores[:count].max())
    score = float(scores[best])
    return (best if score >= confidence else None), score


class SceneModel:
    """Load a trusted game-specific ONNX classifier once and reuse it across frames."""

    def __init__(self, path: Path, size: tuple[int, int], count: int, confidence: float):
        self.net = cv2.dnn.readNetFromONNX(str(path))
        self.size = size
        self.count = count
        self.confidence = confidence

    def logits(self, image) -> np.ndarray:
        self.net.setInput(prepare_rgb(image, self.size)[None])
        return self.net.forward().ravel()

    def predict(self, image) -> tuple[int | None, float]:
        return decode(self.logits(image), self.count, self.confidence)
