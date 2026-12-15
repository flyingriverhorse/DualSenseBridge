"""Keep the held-map comparison fair and verify the exported models."""

from dataclasses import replace
from pathlib import Path

import pytest

from .regions import GAME, REPLAY, check, fit_region, regions
from ..gameplay.data import load


def test_center_and_lower_keep_the_same_dimensions() -> None:
    jobs = regions()
    assert jobs["middle"].region[2:] == jobs["lower"].region[2:]
    assert sum(jobs["lower"].region[1::2]) == 1
    for name in ("middle", "lower"):
        assert replace(jobs[name], region=jobs["wide"].region) == jobs["wide"]


def test_one_epoch_ignores_test_images(tmp_path: Path) -> None:
    torch = pytest.importorskip("torch")
    torch.set_num_threads(1)
    job = regions()["lower"]
    frames = load(GAME)
    development = [
        next(f for f in frames if f.split == split and f.equipment == label)
        for split in ("train", "validation")
        for label in job.labels
    ]
    development.append(replace(development[0], split="test", path=Path("never-open.jpg")))
    meta = fit_region(job, development, tmp_path / "lower", "cpu", 1)
    assert meta["examples"] == {"train": 2, "validation": 2}
    assert meta["task"]["confidence"] == job.confidence


def test_saved_regions_reproduce_the_same_predictions() -> None:
    report = check(REPLAY)
    assert set(report) == {"wide", "middle", "lower"}
    for details in report.values():
        assert details["test"]["total"] == 212
        assert details["confirmation"]["total"] == 85
