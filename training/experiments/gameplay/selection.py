"""Rank input variants using development images only, with extra weight on false opens."""

from dataclasses import replace
from io import BytesIO

import numpy as np
import cv2
from PIL import Image, ImageEnhance

from src.detection.scene_cnn import SceneModel, decode
from .data import Frame
from .tasks import Task

THRESHOLDS = (0.85, 0.8, 0.9, 0.95, 0.99, 0.7)


def variants(job: Task) -> list[Task]:
    """Compare RGB, directional edges and their combination on the same labels."""
    choices = [replace(job, features=mode) for mode in ("rgb", "edges", "hybrid")]
    if job.name == "equipment":
        choices.append(replace(choices[-1], size=(144, 96)))
    return choices


def views(image: Image.Image, layout_jitter: bool = False) -> list[Image.Image]:
    """Check exposure and compression without counting transformed views as new data."""
    buffer = BytesIO()
    reduced = image.resize((image.width // 2, image.height // 2), Image.Resampling.BILINEAR)
    reduced.save(buffer, format="JPEG", quality=65)
    buffer.seek(0)
    with Image.open(buffer) as decoded:
        small = decoded.copy()
    brightness = ImageEnhance.Brightness(image)
    images = [image, brightness.enhance(0.6), brightness.enhance(1.3), small]
    if layout_jitter:
        for dx, dy in ((0, -0.15), (0, 0.15), (0.075, -0.075), (-0.075, 0.075)):
            move = np.array([[1, 0, dx * image.width], [0, 1, dy * image.height]], dtype=np.float32)
            shifted = cv2.warpAffine(
                np.asarray(image), move, image.size, borderMode=cv2.BORDER_REPLICATE
            )
            images.append(Image.fromarray(shifted))
    return images


def rank(job: Task, model: SceneModel, rows: list[Frame]) -> list[dict]:
    """Compare per-class error across original, dark, bright and compressed views."""
    if not rows or any(row.split != "validation" for row in rows):
        raise ValueError("Compare candidates on validation frames only.")
    measured = []
    for row in rows:
        index = job.labels.index(job.label(row))
        logits = [model.logits(image) for image in views(job.crop(row), job.layout_jitter)]
        measured.append((index, logits))
    counts = np.bincount([index for index, _ in measured], minlength=len(job.labels))
    if not counts.all():
        raise ValueError("Validation needs examples for every class.")
    results = []
    for confidence in THRESHOLDS:
        errors = np.zeros((len(measured[0][1]), len(counts)), dtype=np.int64)
        for actual, outputs in measured:
            for i, logits in enumerate(outputs):
                index, _ = decode(logits, len(counts) - 1, confidence)
                predicted = len(counts) - 1 if index is None else index
                errors[i, actual] += int(actual != predicted)
        # Original views have half the weight. The fallback class counts twice
        # because false positives could pause recognition or change an effect.
        cost = errors / counts
        cost[:, -1] *= 2
        cost[0, :] *= len(errors) - 1
        results.append(
            {
                "task": job.name,
                "features": job.features,
                "width": job.size[0],
                "height": job.size[1],
                "confidence": confidence,
                "original_errors": int(errors[0].sum()),
                "false_activations": int(errors[0, -1]),
                "dark_errors": int(errors[1].sum()),
                "bright_errors": int(errors[2].sum()),
                "compressed_errors": int(errors[3].sum()),
                "shift_errors": int(errors[4:].sum()),
                "cost": float(cost.sum() / (2 * (len(errors) - 1) * (len(counts) + 1))),
            }
        )
    return results
