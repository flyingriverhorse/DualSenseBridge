"""Exercise the small CNNs and verify that fitting never reads a test image."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from .data import GAMES, load
from .tasks import tasks


def test_prompt_and_wheel_decisions_are_separate_from_map_recognition():
    metro, rdr = (tasks(game) for game in GAMES)
    assert [t.name for t in metro] == ["equipment", "menu", "hud"]
    assert [t.name for t in rdr] == ["equipment", "menu"]
    for job in (*metro, *rdr):
        assert job.labels[-1] in ("unknown", "closed")
        assert len(set(job.labels)) == len(job.labels)


def test_train_one_epoch_without_access_to_test_files(tmp_path):
    torch = pytest.importorskip("torch")
    from .train import compare

    torch.set_num_threads(1)
    job = tasks(GAMES[0])[2]
    frames = load(GAMES[0])
    rows = [
        next(f for f in frames if f.split == s and f.hud == v)
        for s in ("train", "validation")
        for v in job.labels
    ]
    rows.append(replace(rows[0], split="test", path=Path("never-open-this.jpg")))
    result = compare(job, rows, tmp_path, "cpu", 1)
    assert result["selected_epoch"] == 1
    assert result["examples"] == {"train": 3, "validation": 3}
    assert result["max_logit_error"] < 1e-4
    assert len((tmp_path / "csv/selection.csv").read_text().splitlines()) == 19
    model = job.model(tmp_path)
    for frame in rows[:-1]:
        assert np.isfinite(model.logits(job.crop(frame))).all()


def test_no_fit_with_a_missing_class(tmp_path):
    pytest.importorskip("torch")
    from .train import fit

    job = tasks(GAMES[1])[0]
    rows = [f for f in load(GAMES[1]) if f.equipment == "unknown"][:2]
    with pytest.raises(ValueError, match="map"):
        fit(job, rows, tmp_path, "cpu", 1)


def test_candidate_ranking_refuses_any_test_image(tmp_path):
    from .selection import rank
    from src.detection.scene_cnn import SceneModel

    job = tasks(GAMES[0])[0]
    reserved = next(f for f in load(GAMES[0]) if f.split == "test")
    # No external files should be read before checking the split.
    with pytest.raises(ValueError, match="validation"):
        rank(
            job, SceneModel.__new__(SceneModel), [replace(reserved, path=tmp_path / "missing.jpg")]
        )


def test_layout_jitter_keeps_maps_fixed_and_adds_shifted_validation_crops():
    from .selection import views

    frame = next(row for row in load(GAMES[0]) if row.split == "validation" and row.hud == "book")
    base = tasks(GAMES[0])
    revised = tasks(GAMES[0], layout_jitter=True)
    assert base[0] == revised[0]
    for job in revised[1:]:
        image = job.crop(frame)
        checks = views(image, job.layout_jitter)
        assert len(checks) == 8
        assert checks[0].tobytes() == image.tobytes()
        assert all(im.size == image.size for im in checks[4:])
        assert len({im.tobytes() for im in checks[4:]}) == 4
        assert len(views(image)) == 4
