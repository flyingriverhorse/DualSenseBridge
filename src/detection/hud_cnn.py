"""Game HUD preprocessing shared by offline CNN training and the live detector."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT = 40, 20
MIN_CONFIDENCE = 0.80


@dataclass(frozen=True)
class Candidate:
    """One connected HUD component and its origin within the configured capture region."""

    mask: np.ndarray
    x: int
    y: int
    threshold: int


def candidate(rgb: np.ndarray) -> Candidate | None:
    """Find a single bright glyph, retrying dimmer HUD states at lower thresholds.

    The minimum channel selects neutral foreground pixels while suppressing colored effects.
    Return no result when multiple glyphs compete at the first viable brightness.
    """
    neutral = rgb.min(axis=2)
    height, width = neutral.shape
    for level in (190, 130, 100):
        _, labels, stats, _ = cv2.connectedComponentsWithStats((neutral >= level).astype("uint8"))
        found = []
        for i, (x, y, w, h, area) in enumerate(stats[1:], 1):
            if (
                0.07 * width <= w <= 0.62 * width
                and 0.085 * height < h < 0.38 * height
                and 1.05 < w / h < 6.8
                and 0.10 < area / (w * h) < 0.82
                and 0.40 * width < x + w < 0.98 * width
                and 0 < y < y + h < height
            ):
                found.append((i, int(x), int(y), int(w), int(h)))
        if len(found) > 1:
            return None
        if found:
            i, x, y, w, h = found[0]
            mask = labels[y : y + h, x : x + w] == i
            return Candidate(mask.astype(np.uint8) * 255, x, y, level)
    return None


def icon_grid(mask: np.ndarray) -> np.ndarray:
    """Fit the glyph inside a 40 by 20 grayscale canvas without stretching its aspect."""
    height, width = mask.shape
    scale = min((WIDTH - 2) / width, (HEIGHT - 2) / height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    x, y = (WIDTH - w) // 2, (HEIGHT - h) // 2
    grid = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    grid[y : y + h, x : x + w] = cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA)
    return grid


def decode(logits: np.ndarray, count: int) -> tuple[int | None, float]:
    """Decode known presets plus one explicit rejection class with stable softmax."""
    if logits.shape != (count + 1,) or not np.isfinite(logits).all():
        raise ValueError("Classifier outputs disagree with HUD classes.")
    scores = np.exp(logits - logits.max())
    scores /= scores.sum()
    best = int(scores[:count].argmax())
    score = float(scores[best])
    return (best if score >= MIN_CONFIDENCE else None), score


class CnnModel:
    """Run a game HUD CNN with OpenCV. The last output always means no match."""

    def __init__(self, path: Path, classes: list[dict[str, str]]) -> None:
        """Load the selected CPU model and the corresponding known class order."""
        self.net = cv2.dnn.readNetFromONNX(str(path))
        self.classes = classes

    def logits(self, grid: np.ndarray) -> np.ndarray:
        """Run an already centered uint8 grid once, without resampling it again."""
        if grid.shape != (HEIGHT, WIDTH) or grid.dtype != np.uint8:
            raise ValueError("Expected a grayscale 40 by 20 byte grid.")
        self.net.setInput(grid[None, None].astype(np.float32) / 255.0)
        return self.net.forward().ravel()

    def classify(self, grid: np.ndarray) -> tuple[dict[str, str] | None, float]:
        """Classify a prepared input using the active profile's class order."""
        index, score = decode(self.logits(grid), len(self.classes))
        return (None if index is None else self.classes[index]), score

    def predict(self, icon) -> tuple[dict[str, str] | None, float]:
        """Normalize an extracted grayscale component from a live capture."""
        return self.classify(icon_grid(np.asarray(icon)))
