"""Lightweight, offline classification of a game-specific equipment icon."""

from pathlib import Path

import cv2
import numpy as np


def features(aspect, grid):
    """Use log width/height so a proportional stretch has the same cost at each scale."""
    return np.append(grid, 1.5 * np.log(aspect))


class HudModel:
    """Load a game's fixed-size ONNX classifier and map its outputs to effects."""

    def __init__(self, path: Path, classes: list[dict[str, str]]) -> None:
        self.net = cv2.dnn.readNetFromONNX(str(path))
        self.classes = classes

    def predict(self, icon):
        """Return the matching effect and score, abstaining on unfamiliar icons."""
        grid = cv2.resize(np.asarray(icon), (6, 4), interpolation=cv2.INTER_AREA).flatten() / 255.0
        return self.classify(features(icon.width / icon.height, grid))

    def classify(self, x):
        """Run one feature vector using the class order from the sibling profile."""
        self.net.setInput(np.append(x, x @ x).astype(np.float32).reshape(1, -1))
        scores = self.net.forward().ravel()
        if len(scores) != len(self.classes) or not np.isfinite(scores).all():
            raise ValueError("Classifier outputs disagree with HUD classes.")
        best, runner_up = np.argsort(scores)[-2:][::-1]
        # Similarity scores are not probabilities. Reject novel and ambiguous glyphs.
        score = float(np.clip(scores[best], 0, 1))
        if score < 0.55 or score - scores[runner_up] < 0.15:
            return None, score
        return self.classes[int(best)], score
