"""Detect an open menu and optionally follow its highlighted direction."""

from dataclasses import dataclass

import cv2
import numpy as np

from src.detection.dynamic import bounds
from src.detection.scene_cnn import SceneModel
from src.games.vision import RadialMenu, wheel_reader


SIZE = 240


@dataclass(frozen=True)
class WheelReading:
    """A highlight is provisional. A stable direction is emitted once at closure."""

    visible: bool
    similarity: float
    highlight: str | None = None
    selection: str | None = None
    preset: str | None = None


def _pixels(image):
    return cv2.resize(np.asarray(image.convert("RGB")), (SIZE, SIZE), interpolation=cv2.INTER_AREA)


def _edges(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 40, 100)


def wheel_geometry(edges):
    """Look for a rim and well-separated dividers without knowing the menu layout."""
    half = SIZE // 2
    # In polar coordinates each row is one degree, each column a distance from the center.
    polar = cv2.warpPolar(edges, (half, 360), (half - .5, half - .5), half,
                          cv2.WARP_POLAR_LINEAR | cv2.WARP_FILL_OUTLIERS)
    rings = cv2.dilate(polar, np.ones((1, 5), np.uint8)).mean(axis=0) / 255.
    # Search for a prominent outer rim. Busy scenes can have many incidental short edges.
    peak = float(rings[half // 3:].max())
    if peak < .65:
        return 0.
    radius = int(np.flatnonzero(rings >= peak - .08)[-1])
    background = float(rings[int(.56 * radius):int(.90 * radius)].mean())
    contrast = (peak - background) / max(1e-6, 1 - background)
    if contrast <= 0.:
        return 0.
    radial = cv2.dilate(polar, np.ones((5, 1), np.uint8))
    # Dividers extend across the annulus. Lines crossing the hub often belong to a reticle.
    spokes = radial[:, int(.52 * radius):int(.93 * radius)].mean(axis=1) / 255.
    # Near the center the same line spans more degrees. Allow for both sides of that line.
    inner = polar[:, int(.12 * radius):int(.36 * radius)]
    hub = cv2.dilate(inner, np.ones((13, 1), np.uint8)).mean(axis=1) / 255.
    angles = np.flatnonzero((spokes > .70) & (spokes > hub + .18))
    # Group neighboring edges of one divider, including those spanning 359 and 0 degrees.
    gaps = np.diff(np.r_[angles, angles[:1] + 360])
    if np.count_nonzero(gaps > 7) < 4 or gaps.max() > 110 or spokes.mean() > .52:
        return 0.
    return contrast


class RadialDetector:
    """Pause item recognition as soon as the menu appears and debounce its disappearance."""

    @classmethod
    def from_pack(cls, pack):
        """Resolve the same per-game assets for live capture and local previews."""
        cfg = pack.feedback.radial
        reference = pack.visual(cfg.reference) if cfg.reference else None
        model = pack.visual_model(cfg.model, pack.defaults.radial.model) if cfg.model else None
        detector = cls(cfg, reference, model_path=model)
        if cfg.icons and cfg.samples:
            try:
                detector.reader.load_samples(
                    (s, detector.window_crop(pack.visual(s.image))) for s in cfg.samples
                )
            except (OSError, ValueError, cv2.error) as error:
                detector.reader.warning = f"Wheel samples unavailable ({error})"
        return detector

    def __init__(self, config: RadialMenu, reference=None, *, model_path=None):
        self.config = config
        self.reset()
        self.outline = None
        self.classifier = None
        if config.model and model_path is None:
            raise ValueError("Missing game menu model.")
        reader = wheel_reader(config.marker)
        self.reader = reader(config, model_path) if reader else None
        if config.model:
            self.classifier = SceneModel(model_path, config.input_size, 1, config.open_threshold)
            return
        if reference is None:
            return
        y, x = np.indices((SIZE, SIZE), dtype=np.float32) - (SIZE - 1) / 2
        radius = np.hypot(x, y) / (SIZE / 2)
        # Ignore the center and the outer corners. Count matching edges with a little
        # tolerance for anti-aliasing, rescaling and a change of highlighted wedge.
        self.search = (radius >= .28) & (radius <= 1.)
        self.outline = (_edges(_pixels(reference)) != 0) & self.search
        if self.outline.sum() < 80:
            raise ValueError("The menu reference needs a clear outline.")

    def reset(self):
        """Clear visibility and any partial closure on focus loss."""
        self.visible = False
        self._misses = 0
        self._highlight = None
        self._stable = None
        self._preset = self._stable_preset = None

    def window_crop(self, image):
        """Extract the same capture as the desktop from a full game screenshot."""
        if self.config.region:
            x, y, w, h = bounds((0, 0, *image.size), self.config.region)
        else:
            w = h = min(image.size)
            x, y = (image.width - w) // 2, (image.height - h) // 2
        return image.crop((x, y, x + w, y + h))

    def inspect_window(self, image):
        return self.inspect(self.window_crop(image))

    def inspect(self, image):
        """Measure a screenshot without affecting the live session."""
        if self.classifier is not None:
            # Use a single capture for the banner, cursor and smaller CNN input.
            view = image
            if self.config.model_region:
                x, y, w, h = bounds((0, 0, *image.size), self.config.model_region)
                view = image.crop((x, y, x + w, y + h))
            index, score = self.classifier.predict(view)
            return self._reading(image, index == 0, score)
        edges = _edges(_pixels(image))
        if self.outline is None:
            score = wheel_geometry(edges)
            return self._reading(image, score >= self.config.open_threshold, score)
        live = cv2.dilate(edges, np.ones((5, 5), np.uint8)) != 0
        match = float(live[self.outline].mean())
        background = float(live[self.search].mean())
        # Discount accidental overlap in richly textured scenes.
        similarity = max(0., (match - background) / max(1e-6, 1 - background))
        return self._reading(image, similarity >= self.config.open_threshold, similarity)

    def _reading(self, image, visible, score):
        highlight, preset = self.reader.read(image) if visible and self.reader else (None, None)
        return WheelReading(visible, score, highlight, preset=preset)

    def update(self, image):
        """Require two equal highlights followed by two closed frames for a selection."""
        reading = self.inspect(image)
        if reading.visible:
            repeated = not self._misses and self._highlight == reading.highlight
            self._stable = reading.highlight if repeated else None
            self._stable_preset = reading.preset if repeated and self._preset == reading.preset else None
            self._preset = reading.preset
            self._highlight = reading.highlight
            self.visible = True
            self._misses = 0
        elif self.visible:
            self._misses += 1
            if self._misses >= 2:
                selection, preset = self._stable, self._stable_preset
                self.reset()
                return WheelReading(False, reading.similarity, selection=selection, preset=preset)
        return WheelReading(self.visible, reading.similarity, self._highlight)
