"""Read colored wheel highlights and match their icons against local examples."""

import cv2
import numpy as np


SIZE = 432


def arc_sector(marked, count, offset=0):
    """Vote by visible angle on the rim, rejecting competing highlights."""
    # OpenCV starts on the right. Sector zero is centered at the top plus offset.
    angles = (np.flatnonzero(marked) + 90 - offset) % 360
    indices = ((angles * count / 360 + .5).astype(int)) % count
    bins = np.bincount(indices, minlength=count)
    winner = int(bins.argmax())
    span = 360 / count
    if bins[winner] < .55 * span or len(angles) - bins[winner] > .32 * span:
        return None
    return winner


def icon_patch(rgb, center, radius, angle, distance):
    """Return a consistently scaled grayscale search area around one glyph."""
    cx, cy = center
    x = cx + round(distance * radius * np.sin(angle))
    y = cy - round(distance * radius * np.cos(angle))
    side = round(.94 * radius)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    crop = cv2.getRectSubPix(gray, (side, side), (x, y))
    pixels = cv2.resize(crop, (64, 64), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(pixels, (3, 3), .65)


class WheelIcons:
    """Match only the highlighted glyph, grouping similar icons by controller effect."""

    def __init__(self, path, sectors):
        self.templates = [[] for _ in range(sectors)]
        if path is None:
            return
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


class ArcReader:
    """Read an evenly divided wheel using only the profile and highlighted PNGs."""

    hint = "Follows the colored highlight on the wheel."
    instructions = "Hold a highlighted icon briefly, then close the wheel. Cancelling can also switch effects."

    def __init__(self, config, _model_path):
        layout = config.marker
        self.layout = layout
        self.center = tuple(round(v * SIZE) for v in layout.center)
        self.radius = round(layout.radius * SIZE)
        color = np.frombuffer(bytes.fromhex(layout.color[1:]), dtype=np.uint8)
        self.hue = int(cv2.cvtColor(color.reshape(1, 1, 3), cv2.COLOR_RGB2HSV)[0, 0, 0])
        self.icons = None
        self.warning = ""

    def locate(self, image):
        rgb = cv2.resize(np.asarray(image.convert("RGB")), (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        # Sample a thin band around the configured ring. Hue wraps at red.
        ring = cv2.warpPolar(rgb, (self.radius + 5, 360), self.center, self.radius + 5,
                             cv2.WARP_POLAR_LINEAR | cv2.WARP_FILL_OUTLIERS)
        h, s, v = cv2.split(cv2.cvtColor(ring[:, -9:], cv2.COLOR_RGB2HSV))
        delta = np.abs(h.astype(np.int16) - self.hue)
        colored = (np.minimum(delta, 180 - delta) <= 12) & (s >= 80) & (v >= 80)
        count = len(self.layout.directions)
        slot = arc_sector(colored.any(axis=1), count, self.layout.offset)
        if slot is None:
            return None
        angle = np.deg2rad(self.layout.offset + slot * 360 / count)
        return slot, icon_patch(rgb, self.center, self.radius, angle, self.layout.icon_radius)

    def load_samples(self, samples):
        """Infer each example's sector once. Never infer a preset from a slot alone."""
        count = len(self.layout.directions)
        icons = WheelIcons(None, count)
        # Keep the template inside the sector, away from the colored outer rim.
        half = round(64 * min(.24, .8 * (1 - self.layout.icon_radius),
                              .8 * self.layout.icon_radius * np.sin(np.pi / count)))
        start = 32 - half
        for sample, image in samples:
            result = self.locate(image)
            if result is None:
                raise ValueError(f"No single highlight in {sample.image}")
            slot, pixels = result
            patch = pixels[start:32+half, start:32+half].copy()
            if half < 4 or patch.std() < 8:
                raise ValueError(f"No clear icon in {sample.image}")
            icons.templates[slot].append((start, start, patch, sample.preset))
        self.icons = icons

    def read(self, image):
        arc = self.locate(image)
        if arc is None:
            return None, None
        slot, pixels = arc
        preset = self.icons.match(slot, pixels) if self.icons else None
        return self.layout.directions[slot], preset
