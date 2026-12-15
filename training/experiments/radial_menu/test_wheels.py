"""Check the menu study's split boundaries and desktop behavior."""

from dataclasses import replace
from pathlib import Path

import pytest

from ..gameplay.data import wheel_frames
from .wheels import development, partial_views, review, STUDY


def test_training_rows_never_include_held_out_pages() -> None:
    rows = development()
    assert {r.split for r in rows} == {"train", "validation"}
    assert sum(r.menu == "open" and r.split == "train" for r in rows) == 15
    assert sum(r.menu == "open" and r.split == "validation" for r in rows) == 4


def test_partial_views_keep_the_original_and_stay_inside_the_frame():
    for x, y, w, h in partial_views().values():
        assert 0 < w < 1 and 0 < h < 1
        assert 0 <= x and x + w <= 1
        assert 0 <= y and y + h <= 1


def test_one_epoch_can_train_without_opening_a_test_file(tmp_path: Path):
    torch = pytest.importorskip("torch")
    torch.set_num_threads(1)
    from .train_wheels import train

    rows = wheel_frames()
    sample = [
        next(r for r in rows if r.split == part and r.menu == label)
        for part in ("train", "validation")
        for label in ("open", "closed")
    ]
    sample.append(replace(sample[0], split="test", path=Path("never-open-this.jpg")))
    out = tmp_path / "run"
    result = train(sample, out, "cpu", epochs=1)
    assert result["examples"] == {"train": 2, "validation": 2}
    assert (out / "menu.onnx").is_file()
    with pytest.raises(FileExistsError):
        train(sample, out, "cpu", epochs=1)


def test_replay_preserves_tab_and_gameplay_counts() -> None:
    report = review(STUDY, check=True)
    latest = report["additional"]
    assert latest["expanded"]["total"] == 123
    assert latest["by_tab"]["weapons"]["total"] == 16
    assert latest["sequences"]["steps"] == 260
