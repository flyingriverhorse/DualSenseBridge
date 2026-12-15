"""007 icon classifier checks. Only coarse measurements are stored here."""

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.detection.hud_model import HudModel


@pytest.mark.parametrize(
    "aspect,density,preset",
    [
        (1.36, "899993013994000196000077", "gun_semi"),
        (2.56, "676995000466000027000007", "gun_semi"),
        (3.08, "323422344946001432001310", "gun_auto"),
        (3.47, "334521346958002512002220", "gun_auto"),
        (3.24, "888993463465000006000005", "gun_heavy"),
        (2.12, "557897779993002993000580", None),
        (3.10, "000000000000000000000000", None),
    ],
)
def test_model_classifies_or_abstains(aspect, density, preset):
    values = np.array(list(density), dtype=float).reshape(4, 6)
    icon = Image.fromarray((values * (255 / 9)).astype("uint8"))
    icon = icon.resize((round(120 * aspect), 120), Image.Resampling.NEAREST)
    root = Path(__file__).resolve().parents[1] / "training/experiments/kernel_ridge/007_first_light"
    path = root / "model.onnx"
    classes = json.loads((root / "profile.json").read_text(encoding="utf-8"))["hud"]["classes"]
    result, score = HudModel(path, classes).predict(icon)
    assert (result and result["preset"]) == preset
    assert 0 <= score <= 1
