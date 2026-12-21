"""Verify the shipped classifier's label order and each output on calibration data."""

import json
from pathlib import Path

import numpy as np

from src.detection.hud_cnn import CnnModel

ROOT = Path(__file__).parent
PROFILE = ROOT.parents[2] / "profiles/resident_evil_requiem"


def test_equipped_weapon_outputs():
    settings = json.loads((PROFILE / "profile.json").read_text(encoding="utf-8"))
    hud = settings["hud"]
    classes = hud["classes"]
    model = CnnModel(PROFILE / "model.onnx", classes)
    with np.load(ROOT / "review.npz", allow_pickle=False) as samples:
        assert samples["names"].tolist() == [c["name"] for c in classes]
        labels, grids = samples["labels"], samples["grids"]
    for index, expected in enumerate([*classes, None]):
        assert any(
            result == expected and (result is None or score >= hud["confidence"])
            for grid in grids[labels == index]
            for result, score in [model.classify(grid)]
        )
