"""Exercise the shared HUD preprocessing and ONNX confidence decisions."""

import numpy as np
import pytest

from src.hud_cnn import CnnModel, candidate, decode, icon_grid


@pytest.mark.parametrize("brightness, level", [(250, 190), (174, 130), (100, 100)])
def test_unique_candidate_is_the_same_at_each_brightness(brightness, level):
    """Select the first viable brightness and retain only pixels in the component."""
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    frame[50:57, 120:155] = brightness
    frame[57:66, 148:155] = brightness
    frame[60, 123] = 255
    found = candidate(frame)
    assert found and (found.x, found.y, found.threshold) == (120, 50, level)
    assert found.mask.shape == (16, 35) and found.mask[10, 3] == 0
    grid = icon_grid(found.mask)
    assert grid.shape == (20, 40) and grid[0].max() == 0
    assert grid[4, 8] == 255 and grid[15, 8] == 0


def test_unrelated_bright_colours_do_not_count_as_white():
    """The weakest channel must exceed the minimum luminance threshold."""
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    frame[50:57, 120:155] = [255, 98, 255]
    frame[57:66, 148:155] = [255, 98, 255]
    assert candidate(frame) is None


def test_confident_matches_and_explicit_rejections():
    """Uncertain scores, wrong dimensions and the unknown output cannot activate effects."""
    assert decode(np.array([999.0, 1010.0, 985.0, 999.0]), 3)[0] == 1
    assert decode(np.array([0.0, 0.2, 0.4, 0.3]), 3)[0] is None
    assert decode(np.array([0.0, 0.0, 0.0, 9.0]), 3)[0] is None
    for invalid in [np.ones(3), np.array([0.0, np.inf, 0.0, 0.0]), np.full(4, np.nan)]:
        with pytest.raises(ValueError):
            decode(invalid, 3)


def test_refuse_non_grayscale_and_wrong_sized_tensors():
    """Reject malformed input before accessing OpenCV."""
    model = CnnModel.__new__(CnnModel)
    for invalid in [
        np.zeros((20, 40)),
        np.zeros((40, 20), dtype=np.uint8),
        np.zeros((20, 40, 1), dtype=np.uint8),
    ]:
        with pytest.raises(ValueError, match="grid"):
            model.logits(invalid)
