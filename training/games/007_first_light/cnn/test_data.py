"""Exercise extraction, dataset provenance and split isolation without network access."""

import csv
from dataclasses import asdict, replace

import numpy as np
from PIL import Image
import pytest

from src.detection.hud_cnn import WIDTH, HEIGHT, icon_grid

from .data import ROOT as DATASET, SPLITS, configuration, read_grid, read_records
from .prepare import audit, encode, extract


def manifest(folder, records):
    """Write a small copy of the metadata without copying the full dataset."""
    (folder / "config.json").write_bytes((DATASET / "config.json").read_bytes())
    (folder / "csv").mkdir()
    with (folder / "csv" / "samples.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=asdict(records[0]).keys())
        writer.writeheader()
        writer.writerows(map(asdict, records))


def test_reviewed_inputs_have_disjoint_sources_and_grids():
    """Reject repeated screenshots, exact duplicates and visually near-identical grids."""
    rows = read_records(DATASET)
    _, labels = configuration(DATASET)
    assert {p.name for p in (DATASET / "images").glob("*.pgm")} == {r.name for r in rows}
    assert {r.threshold for r in rows} == {100, 130, 190}
    for split in SPLITS:
        assert {r.label for r in rows if r.split == split} == set(labels)
    grids = np.stack([read_grid(DATASET, r) for r in rows]).astype(np.int16)
    for i, current in enumerate(grids[1:], 1):
        assert np.min(np.abs(grids[:i] - current).mean((1, 2)) / 255.0) > 0.006


def test_source_inventory_matches_accepted_and_excluded_examples():
    """Count every candidate once and preserve each publisher's assigned split."""
    rows = read_records(DATASET)
    with (DATASET / "csv" / "sources.csv").open(encoding="utf-8", newline="") as stream:
        pages = list(csv.DictReader(stream))
    with (DATASET / "csv" / "excluded.csv").open(encoding="utf-8", newline="") as stream:
        skipped = list(csv.DictReader(stream))
    assert {r.page for r in rows} <= {p["page"] for p in pages}
    assert sum(int(p["candidates"]) for p in pages) == len(rows) + len(skipped)
    for page in pages:
        matches = [r for r in rows if r.page == page["page"]]
        assert len(matches) == int(page["kept"])
        assert all(r.group == page["group"] and r.split == page["split"] for r in matches)
        assert int(page["screened"]) >= int(page["candidates"])
        for reason in ("similar_grid", "ambiguous", "repeated_frame"):
            assert sum(
                s["id"].startswith(page["id"] + "-") and s["reason"] == reason for s in skipped
            ) == int(page[reason])


@pytest.mark.parametrize("field", ["name", "source_sha256", "pgm_sha256", "url", "page", "group"])
def test_split_leakage_fails_before_reading_any_images(tmp_path, field):
    """Any shared source or sample identity invalidates independent evaluation."""
    rows = read_records(DATASET)
    assert rows[-1].split != rows[0].split
    rows[-1] = replace(rows[-1], **{field: getattr(rows[0], field)})
    manifest(tmp_path, rows)
    with pytest.raises(ValueError, match="duplicate|crosses splits"):
        read_records(tmp_path)


@pytest.mark.parametrize("bad", ["../private.pgm", "../", "C:/game.pgm", "", "a/b.pgm"])
def test_reject_unsafe_paths(tmp_path, bad):
    """Only original PGM filenames are allowed in the manifest."""
    rows = read_records(DATASET)
    rows[0] = replace(rows[0], name=bad)
    manifest(tmp_path, rows)
    with pytest.raises(ValueError, match="filename"):
        read_records(tmp_path)


def test_tampering_is_detected_before_decoding(tmp_path):
    """Even a different but valid bitmap cannot silently replace a sample."""
    row = read_records(DATASET)[0]
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / row.name).write_bytes(b"unexpected")
    with pytest.raises(ValueError, match="checksum"):
        read_grid(tmp_path, row)


def test_all_originals_reproduce_the_reviewed_grids():
    """Prove that every shipped PGM comes from its recorded location in the original frame."""
    assert audit(DATASET, DATASET / "screenshots") == len(read_records(DATASET))


def test_low_brightness_crop_is_centered():
    """Validate RGB threshold, crop coordinates and the one-pixel border."""
    frame = np.zeros((200, 400, 3), dtype=np.uint8)
    frame[137:144, 310:345] = 155
    frame[144:153, 338:345] = 155
    image = Image.fromarray(frame)
    region = [0.5, 0.5, 0.5, 0.5]
    found = extract(image, region)
    assert found and (found.x, found.y, found.threshold) == (310, 137, 130)
    grid = icon_grid(found.mask)
    assert grid.shape == (HEIGHT, WIDTH) and grid[0].max() == 0 and grid[:, -1].max() == 0
    assert 0 < (grid > 0).sum() < grid.size
    assert encode(grid).startswith(b"P2\n40 20\n255\n")


def test_ambiguous_frames_never_become_positive_examples():
    """Two competing components, a blank crop or invalid geometry should not yield an input."""
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    assert extract(Image.fromarray(frame), [0, 0, 1, 1]) is None
    for y in (10, 65):
        frame[y : y + 7, 111:146] = 255
        frame[y + 7 : y + 16, 139:146] = 255
    assert extract(Image.fromarray(frame), [0, 0, 1, 1]) is None
    with pytest.raises(ValueError, match="region"):
        extract(Image.fromarray(frame), [0.9, 0, 0.5, 1])
