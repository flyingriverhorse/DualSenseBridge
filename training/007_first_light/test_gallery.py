"""Check both parts of the 007 viewer against the recorded models and inputs."""

from base64 import b64decode
from importlib import import_module
import json
from pathlib import Path

import numpy as np
import pytest

gallery = import_module("training.007_first_light.make_gallery")


def test_offline_gallery_reproduces_all_inputs_and_decisions():
    """Ensure every rendered bitmap, source link and error label agrees with the model report."""
    source = (gallery.GALLERY / "records.js").read_text(encoding="utf-8")
    payload = json.loads(source.split("const dataset = ", 1)[1].strip().removesuffix(";"))
    metrics = json.loads((gallery.HUD / "metrics.json").read_text(encoding="utf-8"))
    assert payload["minimum"] == metrics["minimum_score"]
    rows = gallery.data.read_records(gallery.HUD)
    assert len(payload["items"]) == len(rows)
    errors = {
        error["file"]: error["predicted"]
        for split in metrics["splits"].values()
        for error in split["errors"]
    }
    for item, row in zip(payload["items"], rows):
        assert item["id"] == Path(row.name).stem == Path(item["file"]).stem
        assert (gallery.HUD / "screenshots" / item["file"]).is_file()
        assert (item["label"], item["split"], item["source"]) == (row.label, row.split, row.page)
        assert item["decision"] == errors.get(row.name, row.label)
        assert np.array_equal(
            np.frombuffer(b64decode(item["grid"]), dtype=np.uint8),
            gallery.data.read_grid(gallery.HUD, row).ravel(),
        )


def test_static_gallery_export_has_english_page_and_only_reviewed_assets(tmp_path):
    """The Pages directory must work under a project subpath and exclude local caches."""
    output = tmp_path / "site"
    gallery.export_site(output)
    page = (output / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in page
    assert '<base href="./gallery/">' in page
    assert "What did the model see?" in page
    assert (output / "gallery/gallery.js").is_file()
    assert (output / "gallery/chase.js").is_file()
    assert (output / "csv/driving.csv").is_file()
    assert 'href="../csv/driving.csv"' in page
    assert "../../../index.html" not in page
    assert 'data-hud="../"' in page
    assert (output / "gallery/records.js").is_file()
    assert (output / "gallery/style.css").is_file()
    assert (output / "csv/samples.csv").is_file()
    assert (output / "metrics.json").is_file()
    assert not (output / "raw").exists() and not (output / "review").exists()
    assert not list(output.rglob("*.onnx")) and not list(output.rglob("*.py"))
    assert len(list((output / "screenshots").iterdir())) == len(
        gallery.data.read_records(gallery.HUD)
    )
    assert len(list((output / "images").glob("*.pgm"))) == len(
        gallery.data.read_records(gallery.HUD)
    )
    with pytest.raises(FileExistsError):
        gallery.export_site(output)


def test_chase_gallery_uses_the_bundled_model_and_actual_hold_decisions():
    script = (gallery.GALLERY / "records.js").read_text(encoding="utf-8")
    payload = json.loads(script.split("const dataset = ", 1)[1].strip().removesuffix(";"))
    saved = payload["chase"]
    frames = {row["id"]: gallery.HUD / "screenshots" / row["file"] for row in payload["items"]}
    result = gallery.chase.replay(frames)
    assert saved["model"] == result["model"] == "chase.onnx"
    assert (saved["enter"], saved["keep"]) == (result["enter"], result["keep"])
    assert saved["sections"] == result["sections"] and len(result["sections"]) == 9
    assert [row["active"] for row in result["steps"]] == [False, False, True, True, True, False]
    cold, first, start, hold, miss, end = saved["steps"]
    assert cold["id"] == hold["id"] and cold["score"] == hold["score"]
    assert saved["keep"] <= cold["score"] < saved["enter"]
    assert first["score"] >= saved["enter"] and start["score"] >= saved["enter"]
    assert miss["score"] < saved["keep"] and miss["lastSeen"] == hold["time"]
    assert saved["grace"] == result["grace"]
    assert saved["grace"] - (miss["time"] - miss["lastSeen"]) == pytest.approx(0.5)
    assert end["time"] - hold["time"] >= saved["grace"]
    for old, new in zip(saved["steps"], result["steps"], strict=True):
        assert old["id"] == new["id"] and old["time"] == new["time"]
        assert old["active"] == new["active"] and old["seen"] == new["seen"]
        assert old["lastSeen"] == new["lastSeen"]
        assert old["score"] == pytest.approx(new["score"], abs=1e-4)
        assert len(b64decode(old["grid"])) == 96 * 96
