"""Read a red cursor on an eight-way wheel with the first menu tab active.

The input is one already-confirmed menu capture. The top banner and outer
arc determine a direction. The center text and item pictures are not labels.
"""

import cv2
import numpy as np


SIZE = 432
DIRECTIONS = ("top", "upper right", "right", "lower right",
              "bottom", "lower left", "left", "upper left")


def _active_tab_center(rgb):
    """Find the bright button prompt above the tabs, then compare their brightness."""
    gray = cv2.cvtColor(rgb[:124], cv2.COLOR_RGB2GRAY)
    # Normalize dim captures without amplifying noise on a flat panel.
    if int(gray.max()) - int(gray.min()) < 72:
        return None
    gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    # Join the small breaks in the prompt without merging it with the row below.
    prompt = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8))
    text = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    # A thin overlay line can otherwise join the prompt to the entire window.
    buttons = (prompt >= 130).astype(np.uint8)
    buttons -= cv2.morphologyEx(buttons, cv2.MORPH_OPEN, np.ones((1, 42), np.uint8))
    _, _, stats, _ = cv2.connectedComponentsWithStats(buttons)
    best = None
    for x, y, w, h, area in stats[1:].tolist():
        cx = x + w // 2
        if not (8 <= w <= 24 and 6 <= h <= 17 and 145 <= cx <= 285 and 3 <= y < 90
                and .8 < w / h < 2.4 and area > .38 * w * h):
            continue
        sides = np.hstack((text[y:y+h, x-16:x-1], text[y:y+h, x+w+1:x+w+16]))
        dark = np.percentile(sides, 80)
        contrast = np.percentile(text[y:y+h, x:x+w], 70) - dark
        if dark > 92 or contrast < 98:
            continue
        # Choose the strongest prompt before checking which tab is lit. A
        # rejected tab must not lead to another search lower on the screen.
        line = text[y+h+2:y+h+int(1.13*h)]
        left = np.percentile(line[:, cx-36:cx-5], 82)
        right = np.percentile(line[:, cx+5:cx+36], 82)
        if max(left, right) > 100 and (best is None or contrast > best[0]):
            best = (contrast, cx, left - right)
    return best[1] if best and best[2] > 35 else None


def red_arc(image):
    """Return a single marked direction, rejecting split, tiny or ambiguous arcs."""
    rgb = cv2.resize(np.asarray(image.convert("RGB")), (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    cx = _active_tab_center(rgb)
    if cx is None:
        return None

    r, g, b = cv2.split(rgb.astype(np.int16))
    mask = ((r > 90) & (r - np.maximum(g, b) > 54)).astype(np.uint8)
    # In the normalized square the wheel sits slightly below the midpoint.
    # Each polar row covers one degree. Find the rim before counting angles
    # so scattered red pixels elsewhere on the screen cannot win a vote.
    polar = cv2.warpPolar(mask, (211, 360), (float(cx), 236.), 211.,
                          cv2.WARP_POLAR_LINEAR | cv2.WARP_FILL_OUTLIERS)
    density = np.convolve(polar.sum(axis=0), np.ones(7), mode="same")
    radius = 110 + int(np.argmax(density[110:200]))
    marked = polar[:, radius-8:radius+9].any(axis=1)
    # OpenCV starts on the right. Center the first 45-degree bin on the top.
    bins = np.roll(marked, 90 + 45 // 2).reshape(8, 45).sum(axis=1)
    winner = int(bins.argmax())
    if bins[winner] < 25 or marked.sum() - bins[winner] > 14:
        return None
    return DIRECTIONS[winner]
