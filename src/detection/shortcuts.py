"""Recognize the item in a highlighted shortcut and retain it after the overlay fades."""

from dataclasses import dataclass

import cv2
import numpy as np

from src.games.vision import Choice, shortcut_reader


@dataclass(frozen=True)
class ShortcutReading:
    position: str
    choice: Choice | None
    score: float


class ShortcutDetector:
    """Compare every slot with the same library. Slots never identify weapons."""

    def __init__(self, pack):
        config = pack.feedback.shortcuts
        self.layout = shortcut_reader(config.layout)
        self.confidence = config.confidence
        self.templates = []
        for sample in config.samples:
            tile = np.asarray(pack.visual(sample.image).convert("L"))
            pixels = self.layout.glyph(tile)
            if pixels.std() < 5:
                raise ValueError(f"No clear icon in {sample.image}")
            # Leave two pixels for capture rounding and changes in resolution.
            self.templates.append((Choice(sample.name, sample.preset), pixels[2:-2, 2:-2].copy()))
        self.reset()

    def reset(self):
        self.previous = None
        self.confirmed = None

    def inspect(self, image):
        """Return None for a hidden overlay, and an empty choice for an unknown icon."""
        found = self.layout.locate(image)
        if found is None:
            return None
        position, tile = found
        pixels = self.layout.glyph(tile)
        scores = {}
        for choice, template in self.templates:
            match = cv2.matchTemplate(pixels, template, cv2.TM_CCOEFF_NORMED)
            scores[choice] = max(scores.get(choice, 0.), float(match.max()))
        ranked = sorted(scores, key=scores.__getitem__, reverse=True)
        best = ranked[0]
        score = scores[best]
        ambiguous = len(ranked) > 1 and score - scores[ranked[1]] < .035
        return ShortcutReading(position, None if ambiguous or score < self.confidence else best, score)

    def update(self, image):
        """Emit each stable change once, including a new choice in the same slot."""
        if image is None:
            self.reset()
            return None
        reading = self.inspect(image)
        if reading is None:
            self.reset()
            return None
        candidate = (reading.position, reading.choice)
        changed = candidate == self.previous and candidate != self.confirmed
        self.previous = candidate
        if changed:
            self.confirmed = candidate
            return reading
        return None
