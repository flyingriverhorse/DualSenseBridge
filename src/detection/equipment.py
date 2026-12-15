"""Local first-person feedback from visual references and optional RGB classifiers."""

import math

import cv2
import numpy as np

from src.detection.scene_cnn import SceneModel
from src.detection.stability import StableMatch


def features(image):
    """Describe texture in the selected region at a consistent scale across resolutions."""
    if min(image.size) < 40:
        return None
    scale = 420 / max(image.size)
    size = tuple(max(1, round(d * scale)) for d in image.size)
    gray = cv2.resize(np.asarray(image.convert("L")), size, interpolation=cv2.INTER_AREA)
    orb = cv2.ORB_create(nfeatures=520, edgeThreshold=10, patchSize=25, fastThreshold=12)
    points, descriptors = orb.detectAndCompute(gray, None)
    if descriptors is None or len(points) < 12:
        return None
    return np.array([p.pt for p in points], np.float32), descriptors, size


def agreement(reference, current):
    """Match distinct ORB points, then require a common position, rotation and scale."""
    source, descriptors, size = reference
    target, observed, _ = current
    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(descriptors, observed, k=2)
    good = sorted((a for a, b in pairs if a.distance < .75 * b.distance), key=lambda m: m.distance)
    unique = {}
    for pair in good:
        unique.setdefault(pair.trainIdx, pair.queryIdx)
    if len(unique) < 10:
        return 0.
    before, after = source[list(unique.values())], target[list(unique)]
    transform, inliers = cv2.estimateAffinePartial2D(before, after, method=cv2.RANSAC,
                                                    ransacReprojThreshold=4., maxIters=400)
    if transform is None:
        return 0.
    valid = before[inliers.ravel() != 0]
    count = len(valid)
    fraction = count / len(unique)
    if count < 10 or fraction < .5 or np.any(np.ptp(valid, axis=0) < np.array(size) * .1):
        return 0.
    a, b = transform[0, :2]
    if not .6 <= math.hypot(a, b) <= 1.6 or abs(math.atan2(b, a)) > math.pi / 4:
        return 0.
    center = np.array(size) / 2
    displacement = transform @ np.append(center, 1) - center
    if np.linalg.norm(displacement) > .35 * max(size):
        return 0.
    return .55 * fraction + .45 * min(count / 35, 1.)


class EquipmentDetector(StableMatch):
    """Match learned examples first. Use a separate game model when no example wins."""

    def __init__(self, pack):
        self.config = pack.feedback.equipment
        self.examples = []
        self.model = None
        self.warning = ""
        for example in self.config.samples:
            try:
                reference = features(pack.visual(example.image))
            except (ValueError, OSError, cv2.error):
                reference = None
            if reference is not None:
                self.examples.append((example, reference))
            else:
                self.warning = "Some first-person examples are unavailable"
        if self.config.model:
            folder = pack.shared if self.config.model == pack.defaults.equipment.model else pack.folder
            try:
                path = (folder / self.config.model).resolve()
                if path.parent != folder.resolve() or not path.is_file():
                    raise ValueError("Invalid local model path.")
                self.model = SceneModel(path, self.config.input_size, len(self.config.classes),
                                        self.config.confidence)
            except (ValueError, OSError, cv2.error):
                self.warning = "First-person model unavailable"
        self.reset()

    @property
    def available(self):
        return bool(self.model or self.examples)

    def match(self, image):
        """A close tie between different presets means unknown, even when both score well."""
        best = {}
        current = features(image) if self.examples else None
        if current is not None:
            for example, reference in self.examples:
                score = agreement(reference, current)
                if score >= .6 and score > best.get(example.preset, (0.,))[0]:
                    best[example.preset] = (score, example)
        if best:
            ranked = sorted(best.values(), key=lambda row: row[0], reverse=True)
            score, winner = ranked[0]
            if len(ranked) > 1 and score - ranked[1][0] < .08:
                return None, score
            return winner.item(), score
        if self.model:
            try:
                index, score = self.model.predict(image)
                return (self.config.classes[index].item() if index is not None else None), score
            except (ValueError, cv2.error):
                self.model = None
                self.warning = "First-person model output unavailable"
        return None, 0.

    def update(self, image, now):
        """Stabilize one first-person observation without reading an icon or a gamepad."""
        return self.accept(*self.match(image), now)
