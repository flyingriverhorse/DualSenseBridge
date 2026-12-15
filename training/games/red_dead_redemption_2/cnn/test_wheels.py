"""Protect the reviewed split and the archived binary menu results."""

import csv
from dataclasses import replace
import json
from pathlib import Path

import pytest
from PIL import Image

from .data import ROOT, audit, load
from .make_gallery import trigger_settings
from .replay import measure, measure_cursor, partial_views


def test_archived_screenshots_and_menu_labels() -> None:
    rows = load()
    assert audit(rows) == {
        "train": 226,
        "validation": 66,
        "test": 72,
        "confirmation": 54,
        "additional": 123,
    }
    assert {row.path for row in rows} == set((ROOT / "screenshots").glob("*.jpg"))
    assert sum(r.menu == "open" and r.split == "train" for r in rows) == 15
    assert sum(r.menu == "open" and r.split == "validation" for r in rows) == 4
    with (ROOT / "csv/wheel_tabs.csv").open(newline="", encoding="utf-8") as file:
        headings = [row["file"] for row in csv.DictReader(file)]
    assert sorted(headings) == sorted(row.path.name for row in rows if row.menu == "open")


def test_partial_views_keep_the_original_and_stay_inside_the_frame():
    for x, y, w, h in partial_views().values():
        assert 0 < w < 1 and 0 < h < 1
        assert 0 <= x and x + w <= 1
        assert 0 <= y and y + h <= 1


def test_reviewed_directions_do_not_leak_into_other_tabs_or_closed_frames():
    assert measure_cursor(load()) == {
        "correct_direction": 22,
        "correct_preset": 21,
        "direction_only": 1,
        "other_tab_ignored": 28,
        "closed_ignored": 491,
    }


def test_one_epoch_can_train_without_opening_a_test_file(tmp_path: Path):
    torch = pytest.importorskip("torch")
    torch.set_num_threads(1)
    from .train import train

    rows = load()
    sample = [
        next(r for r in rows if r.split == part and r.menu == label)
        for part in ("train", "validation")
        for label in ("open", "closed")
    ]
    sample.append(replace(sample[0], split="test", path=Path("never-open-this.jpg")))
    out = tmp_path / "run"
    result = train(sample, out, "cpu", epochs=1)
    assert result["examples"] == {"train": 2, "validation": 2}
    assert (out / "models/menu.onnx").is_file()
    with pytest.raises(FileExistsError):
        train(sample, out, "cpu", epochs=1)


def test_desktop_replay_matches_archived_visibility_counts() -> None:
    results = measure(load())
    assert results["test"] == {"open": 3, "closed": 69}
    assert results["confirmation"] == {"open": 2, "closed": 52}
    assert results["additional"] == {"open": 26, "closed": 97}
    assert results["crops"] == {"open": 124, "closed": 872, "missed": 12, "false_open": 5}


def test_offline_gallery_covers_all_inputs_and_shows_the_confirmed_preset():
    script = (ROOT / "gallery/records.js").read_text(encoding="utf-8")
    data = json.loads(script.split("const dataset = ", 1)[1].strip().removesuffix(";"))
    items = data["items"]
    assert len(items) == len({row["id"] for row in items}) == 541 + 996
    assert {row["file"] for row in items if row["view"] == "full"} == {
        frame.path.name for frame in load()
    }
    assert sum(row["label"] != row["decision"] for row in items) == 17
    assert {ROOT / "images" / row["input"] for row in items} == set(
        (ROOT / "images").rglob("*.png")
    )
    assert data["effects"] == trigger_settings({preset for row in items for preset in row["trace"]})
    for row in items:
        if row["view"] != "full" or row["label"] == "closed":
            assert not row["trace"]
            continue
        assert row["preset"] == row["expected_preset"]
        assert row["trace"] == ["off", "off", "off", row["expected_preset"] or "off"]
    example = next(row for row in items if row["id"] == "wheel-i001")
    assert example["calibration"] and example["trace"][-1] == "gun_semi"
    arrows = next(row for row in items if row["id"] == "wheel-l022")
    assert arrows["menu_text"] == "Dual Wield" and arrows["trace"] == ["off"] * 4
    left = next(row for row in items if row["id"] == "wheel-l036")
    assert left["menu_text"] == "Carbine Repeater" and left["preset"] == "gun_old"
    with Image.open(ROOT / "images" / example["input"]) as image:
        assert image.mode == "RGB" and image.size == (64, 64)
