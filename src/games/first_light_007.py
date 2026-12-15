"""Original 007 First Light HUD layout and pre-CNN extraction rules.

The historical replay uses the original crop. Legacy desktop profiles supply
their own crop and reuse only the mask. Modern profiles use the shared CNN.
"""

import cv2 as cv
import numpy as np
from PIL import Image


def legacy_mask(rgb: np.ndarray) -> np.ndarray | None:
    """Freeze first-pass geometry and the single 190 threshold for comparison with v2."""
    height, width = rgb.shape[:2]
    _, labels, stats, _ = cv.connectedComponentsWithStats((rgb.min(axis=2) >= 190).astype("uint8"))
    masks = []
    for i, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if (
            0.08 * width <= w <= 0.51 * width
            and 0.11 * height < h < 0.37 * height
            and 1.07 < w / h < 5
            and 0.13 < area / (w * h) < 0.71
            and 0.46 * width < x + w < 0.96 * width
            and 0 < y < y + h < height
        ):
            masks.append((labels[y : y + h, x : x + w] == i).astype(np.uint8) * 255)
    return masks[0] if len(masks) == 1 else None


def original_region(image: Image.Image) -> np.ndarray:
    """Return the lower-right game HUD at original resolution."""
    x, y = round(0.70 * image.width), round(0.76 * image.height)
    w, h = round(0.28 * image.width), round(0.23 * image.height)
    return np.asarray(image.crop((x, y, x + w, y + h)).convert("RGB"))
