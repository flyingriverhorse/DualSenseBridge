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
    assert set(labels) == set(range(len(classes) + 1))
    for index, expected in enumerate([*classes, None]):
        samples = grids[labels == index]
        hits = 0
        for grid in samples:
            result, score = model.classify(grid)
            accepted = result if score >= hud["confidence"] else None
            # Every rejection sample must stay neutral. A missed weapon may never select another.
            assert accepted is None or accepted == expected
            hits += int(accepted == expected)
        if expected is not None:
            # Regression floors for these calibration crops at 0.99 confidence.
            minimum = 0.70 if expected["name"] == "B934" else 0.90
            assert hits / len(samples) >= minimum, (expected["name"], hits, len(samples))
