"""On-device vehicle detection for a third-person chase camera."""

import sys
from pathlib import Path

import cv2
import numpy as np

MIN_SCORE = .38
KEEP_SCORE = .30
GRACE_SECONDS = 1.1


def in_driving_view(left, top, right, bottom):
    """Normalized coordinates in a centered square of the game client."""
    return (left >= .06 and right <= .94
            and .34 <= right - left <= .78 and .21 <= bottom - top <= .54
            and .36 <= (left + right) / 2 <= .64 and .37 <= top <= .72
            and .78 <= bottom <= 1.08)


class CarDetector:
    """Decode only the COCO car class from the bundled OpenCV Zoo NanoDet model."""

    def __init__(self):
        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        model = root / "profiles" / "_models" / "nanodet.onnx"
        cv2.setNumThreads(1)  # limit CPU competition with the game
        self.net = cv2.dnn.readNetFromONNX(str(model))
        self.outputs = self.net.getUnconnectedOutLayersNames()

    def score(self, image):
        """Score the strongest car proposal that fits the chase camera geometry."""
        rgb = cv2.resize(np.asarray(image), (416, 416))
        pixels = rgb[:, :, ::-1].astype(np.float32)
        pixels -= (103.53, 116.28, 123.675)
        pixels /= (57.375, 57.12, 58.395)
        self.net.setInput(cv2.dnn.blobFromImage(pixels))
        outputs = self.net.forward(self.outputs)
        # Match classification and distance tensors by their grid size. OpenCV
        # versions differ in the order they return the output layers.
        grids = {(a.shape[-2], a.shape[-1]): a.reshape(-1, a.shape[-1]) for a in outputs}
        best = 0.
        proposals = 0
        for size in (52, 26, 13):
            scores = grids[size * size, 80]
            distances = grids[size * size, 32]
            for i in np.flatnonzero(scores[:, 2] >= KEEP_SCORE):
                if scores[i].argmax() != 2:
                    continue
                bins = distances[i].reshape(4, 8)
                weights = np.exp(bins - bins.max(axis=1, keepdims=True))
                left, top, right, bottom = (weights @ np.arange(8)) / weights.sum(axis=1)
                y, x = divmod(int(i), size)
                if in_driving_view((x + .5 - left) / size, (y + .5 - top) / size,
                                   (x + .5 + right) / size, (y + .5 + bottom) / size):
                    best = max(best, float(scores[i, 2]))
                    proposals += 1
        # A lone weak proposal can come from scenery. Only use weaker scores
        # when multiple grid cells put a large car in the chase area.
        return best if best >= MIN_SCORE or proposals >= 2 else 0.


class ChaseModel:
    """Optional game-specific classifier. Its outputs are background and chase view."""

    def __init__(self, path):
        self.net = cv2.dnn.readNetFromONNX(str(path))

    @staticmethod
    def grayscale(image):
        """Return the pixels before contrast normalization for inference and replay."""
        rgb = cv2.resize(np.asarray(image), (96, 96), interpolation=cv2.INTER_AREA)
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    def score(self, image):
        gray = self.grayscale(image).astype(np.float32)
        view = np.clip((gray - gray.mean()) / (gray.std() + 10), -3, 3)
        self.net.setInput(view[None, None])
        logits = self.net.forward().ravel()
        if logits.shape != (2,) or not np.isfinite(logits).all():
            raise ValueError("Invalid driving model outputs")
        probabilities = np.exp(logits - logits.max())
        return float(probabilities[1] / probabilities.sum())


class DrivingState:
    """Require two strong views to enter. Allow coasting and brief camera cuts."""

    def __init__(self, *, enter_score=MIN_SCORE, keep_score=KEEP_SCORE):
        self.enter_score, self.keep_score = enter_score, keep_score
        self.reset()

    def reset(self):
        self.active = False
        self.last_seen = None
        self.next_check = 0.

    def due(self, now, pedal):
        if not self.active and not pedal:
            self.last_seen = None
            return False
        return now >= self.next_check

    def observe(self, score, now):
        recent = self.last_seen is not None and now - self.last_seen <= 1.2
        if score >= self.enter_score or (self.active and recent and score >= self.keep_score):
            self.active = self.active or recent
            self.last_seen = now
        elif not self.active or now - self.last_seen >= GRACE_SECONDS:
            self.reset()
        if self.active and score < self.keep_score:
            # Retry on the next capture cycle while there is still time to recover.
            self.next_check = now + .15
        else:
            self.next_check = now + (.48 if self.active else .30)
