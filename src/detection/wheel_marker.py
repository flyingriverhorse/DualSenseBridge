"""Template matching for normalized wheel sectors supplied by game readers."""

import cv2
import numpy as np


class WheelIcons:
    """Match only the highlighted glyph, grouping similar icons by controller effect."""

    def __init__(self, path, sectors):
        self.templates = [[] for _ in range(sectors)]
        archive = np.load(path, allow_pickle=False)
        if not isinstance(archive, np.lib.npyio.NpzFile):
            raise ValueError("Expected a wheel icon archive.")
        with archive:
            for key in archive.files:
                slot, x, y, _, preset = key.split("_", 4)
                template = archive[key]
                if (not 0 <= int(slot) < sectors or template.dtype != np.uint8
                        or template.ndim != 2 or min(template.shape) < 4
                        or not 0 <= int(x) <= 64 - template.shape[1]
                        or not 0 <= int(y) <= 64 - template.shape[0]):
                    raise ValueError("Invalid wheel icon template.")
                self.templates[int(slot)].append((int(x), int(y), template, preset))
        if not all(self.templates):
            raise ValueError("Missing wheel sector templates.")

    def match(self, slot, pixels):
        scores = {}
        for x, y, template, preset in self.templates[slot]:
            h, w = template.shape
            # Allow for differences in UI size and the offset of cropped captures.
            area = pixels[max(0, y-12):y+h+7, max(0, x-9):x+w+8]
            score = float(cv2.matchTemplate(area, template, cv2.TM_CCOEFF_NORMED).max())
            scores[preset] = max(score, scores.get(preset, 0.))
        ranked = sorted(scores, key=scores.__getitem__, reverse=True)
        if not ranked or scores[ranked[0]] < .70:
            return None
        if len(ranked) > 1 and scores[ranked[0]] - scores[ranked[1]] < .035:
            return None
        return ranked[0]
