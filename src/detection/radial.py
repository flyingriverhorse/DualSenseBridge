"""Recognize a game's open selection wheel and commit a stable choice on close.

The reference describes geometry only. The changing center label, background outside
the circle and the previous selection color are not templates for an item.
"""

from dataclasses import dataclass

import cv2
import numpy as np

from src.games.vision import RadialMenu


SIZE = 240


@dataclass(frozen=True)
class WheelReading:
    """A hover is temporary. A selection is emitted only once, after two closed frames."""

    visible: bool
    hover: int | None = None
    selected: int | None = None
    cancelled: bool = False
    similarity: float = 0.


def _pixels(image):
    return cv2.resize(np.asarray(image.convert("RGB")), (SIZE, SIZE), interpolation=cv2.INTER_AREA)


def _edges(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 40, 100)


class RadialDetector:
    """Compare the ring outline and count highlight pixels in clockwise sectors."""

    def __init__(self, config: RadialMenu, reference):
        self.config = config
        self.color = np.array(list(bytes.fromhex(config.highlight[1:])), dtype=np.int16)
        y, x = np.indices((SIZE, SIZE), dtype=np.float32) - (SIZE - 1) / 2
        radius = np.hypot(x, y) / (SIZE / 2)
        angle = np.degrees(np.arctan2(x, -y)) - config.first_angle
        count = len(config.slots)
        sectors = np.floor(angle * count / 360 + .5).astype(np.int32) % count
        ring = (radius >= config.inner_radius) & (radius <= config.outer_radius)
        self.sectors = sectors[ring]
        self.ring = ring
        self.totals = np.maximum(1, np.bincount(self.sectors, minlength=count))
        # Ignore the center and the outer corners. Count matching edges with a little
        # tolerance for anti-aliasing, rescaling and a change of highlighted wedge.
        self.search = (radius >= .28) & (radius <= 1.)
        self.outline = (_edges(_pixels(reference)) != 0) & self.search
        if self.outline.sum() < 80:
            raise ValueError("Select the open wheel with its rim and slot boundaries visible.")
        self.reset()

    def reset(self):
        """Forgetting a menu on focus loss must never turn a hover into a selection."""
        self.visible = False
        self.hover = None
        self._hits = self._misses = 0

    def inspect(self, image):
        """Measure an isolated frame, including calibration previews, without committing."""
        pixels = _pixels(image)
        live = cv2.dilate(_edges(pixels), np.ones((5, 5), np.uint8)) != 0
        match = float(live[self.outline].mean())
        background = float(live[self.search].mean())
        # Discount accidental overlap in richly textured scenes.
        similarity = max(0., (match - background) / max(1e-6, 1 - background))
        if similarity < self.config.open_threshold:
            return WheelReading(False, similarity=similarity)
        colors = np.abs(pixels[self.ring].astype(np.int16) - self.color)
        highlighted = colors.max(axis=1) <= self.config.tolerance
        fractions = np.bincount(self.sectors[highlighted], minlength=len(self.totals)) / self.totals
        runner_up, best = np.argsort(fractions)[-2:]
        confident = (fractions[best] >= self.config.min_fill and fractions[runner_up] < fractions[best] * .75)
        return WheelReading(True, int(best) if confident else None, similarity=similarity)

    def update(self, image):
        """Debounce highlights and menu closure. An ambiguous last hover cancels the choice."""
        reading = self.inspect(image)
        if reading.visible:
            self.visible = True
            self._misses = 0
            self._hits = self._hits + 1 if self.hover == reading.hover else 1
            self.hover = reading.hover
            return reading
        if not self.visible:
            return reading
        self._misses += 1
        if self._misses < 2:
            return WheelReading(True, self.hover, similarity=reading.similarity)
        selected = self.hover if self._hits >= 2 else None
        if selected is not None and self.config.slots[selected] is None:
            selected = None
        self.reset()
        return WheelReading(False, selected=selected, cancelled=selected is None, similarity=reading.similarity)
