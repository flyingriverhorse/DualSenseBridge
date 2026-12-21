"""Resident Evil Requiem's in-game shortcut overlay, separate from inventory editing."""

import cv2
import numpy as np

# Coordinates inside the 768 x 432 capture at 1080p. Each D-pad arm can
# select two bindings. Both the position and the binding can change mid-swap.
ARMS = (
    ("Up", (383, 200), ((384, 120), (384, 42))),
    ("Down", (383, 232), ((384, 312), (384, 390))),
    ("Left", (367, 216), ((258, 216), (110, 216))),
    ("Right", (399, 216), ((510, 216), (658, 216))),
)


def _border(gray, x, y):
    """Measure all four bright edges against the inside of a shortcut tile."""
    tile = gray[y-39:y+39, x-74:x+74]
    rows = tile[:, 12:-12].mean(axis=1)
    cols = tile[14:-14].mean(axis=0)
    rim = min(rows[:9].max(), rows[-9:].max(), cols[:9].max(), cols[-9:].max())
    inside = rows[11:-11].mean()
    return rim if rim - inside >= 20 else 0.


def locate(image):
    """Use the lit D-pad arm to rule out bright scenery and unrelated panels."""
    gray = cv2.resize(np.asarray(image.convert("L")), (768, 432), interpolation=cv2.INTER_LINEAR)
    pads = np.array([gray[y-4:y+4, x-4:x+4] for _, (x, y), _ in ARMS])
    levels = pads.mean(axis=(1, 2))
    dark, _, other, bright = sorted(levels)
    if bright - other < 25 or other - dark > 14 or pads.std(axis=(1, 2)).max() > 14:
        return None

    direction, _, centers = ARMS[int(levels.argmax())]
    scores = [_border(gray, *center) for center in centers]
    if max(scores) < bright or abs(scores[0] - scores[1]) < 12:
        return None
    slot = int(scores[1] > scores[0])
    x, y = centers[slot]
    return f"{direction} {slot + 1}", gray[y-29:y+29, x-64:x+64]


def glyph(tile):
    """Keep weapon edges and exclude the changing ammunition counter."""
    if tile.shape != (58, 128):
        raise ValueError("Expected a 128 by 58 shortcut crop.")
    smooth = cv2.GaussianBlur(tile, (3, 3), .8)
    dx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0)
    dy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1)
    edges = cv2.magnitude(dx, dy)
    edges[36:, 56:] = 0
    pixels = cv2.resize(edges, (64, 29), interpolation=cv2.INTER_AREA)
    return cv2.convertScaleAbs(cv2.GaussianBlur(pixels, (3, 3), .8))


def equipped_icon(rgb):
    """Only classify an equipped icon when one of the ammo counters is visible."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    window = cv2.resize(gray, (248, 200), interpolation=cv2.INTER_LINEAR)
    # Look for narrow bright digit strokes, including the infinity symbol.
    # The number itself never enters the classifier.
    counters = (window[:48, 120:188], window[145:176, 120:190])
    kernel = np.ones((9, 9), np.uint8)
    if not any(np.count_nonzero(cv2.morphologyEx(c, cv2.MORPH_TOPHAT, kernel) > 40) >= 30
               for c in counters):
        return None
    # Leon's icon sits next to the health ring. Grace's sits lower and farther right.
    tile = window[48:144, 60:212]
    smooth = cv2.GaussianBlur(tile, (3, 3), .8)
    dx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0)
    dy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1)
    edges = cv2.magnitude(dx, dy)
    pixels = cv2.resize(edges, (38, 18), interpolation=cv2.INTER_AREA)
    return cv2.convertScaleAbs(pixels, alpha=200 / max(30., float(pixels.max())))
