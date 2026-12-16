"""Exercise the saved review tools and teaching material without internet or PyTorch."""

from base64 import b64decode
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

import numpy as np
import pytest

from .data import ROOT, read_grid, read_records

# The game directory starts with digits. importlib supports its actual filesystem name.
PACKAGE = "training.games.007_first_light.experiments"


def test_full_inventory_and_review_material():
    """The training set, reviewed exclusions and rejected frame catalogue must agree."""
    collect = import_module(PACKAGE + ".collection.cnn_collect")
    entries = collect.inventory()
    hashes = {r["sha256"] for r in entries}
    assert len(entries) == len(hashes) == len({r["file"] for r in entries})
    assert collect.verify() == sum(row["decision"] != "no_candidate" for row in entries)
    kept = {Path(r["file"]).stem: r["sha256"] for r in entries if r["decision"] == "kept"}
    assert kept == {Path(row.name).stem: row.source_sha256 for row in read_records(ROOT)}
    with pytest.raises(ValueError):
        collect.source({"file": "../not-local.png", "decision": "kept"})
    with pytest.raises(ValueError):
        collect.restore(
            {"file": "local.png", "decision": "no_candidate", "url": "https://example.org/a.png"}
        )


def test_controlled_experiment_has_no_stale_exports():
    """Check both weight identities, the validation denominators and decisions."""
    experiment = ROOT.parent / "experiments"
    report = json.loads((experiment / "comparison.json").read_text(encoding="utf-8"))
    metrics = json.loads((ROOT / "metrics.json").read_text(encoding="utf-8"))
    assert (
        report["augmentation"]["original"]["confusion"]
        == metrics["splits"]["validation"]["confusion"]
    )
    assert report["augmentation"]["model_sha256"] == metrics["model_sha256"]
    for key, directory in [
        ("augmentation", ROOT),
        ("no_augmentation", experiment / "no_augmentation"),
    ]:
        model = directory / "model.onnx"
        history = json.loads((directory / "history.json").read_text(encoding="utf-8"))
        assert (
            sha256(model.read_bytes()).hexdigest()
            == history["model_sha256"]
            == report[key]["model_sha256"]
        )
        assert history["augmentation"] == (key == "augmentation")
        assert (
            history["epochs"][history["best_epoch"] - 1]["validation_macro_f1"]
            == report[key]["original"]["macro_f1"]
        )
        assert report[key]["translations"]["count"] == 4 * history["validation_count"]
    assert import_module(PACKAGE + ".compare").compare() == report


def test_offline_gallery_reproduces_all_inputs_and_decisions():
    """Ensure every rendered bitmap, source link and error label agrees with the model report."""
    source = (ROOT / "gallery" / "records.js").read_text(encoding="utf-8")
    payload = json.loads(source.split("const dataset = ", 1)[1].strip().removesuffix(";"))
    metrics = json.loads((ROOT / "metrics.json").read_text(encoding="utf-8"))
    assert payload["minimum"] == metrics["minimum_score"]
    rows = read_records(ROOT)
    assert len(payload["items"]) == len(rows)
    errors = {
        error["file"]: error["predicted"]
        for split in metrics["splits"].values()
        for error in split["errors"]
    }
    for item, row in zip(payload["items"], rows):
        assert item["id"] == Path(row.name).stem == Path(item["file"]).stem
        assert (ROOT / "screenshots" / item["file"]).is_file()
        assert (item["label"], item["split"], item["source"]) == (row.label, row.split, row.page)
        assert item["decision"] == errors.get(row.name, row.label)
        assert np.array_equal(
            np.frombuffer(b64decode(item["grid"]), dtype=np.uint8), read_grid(ROOT, row).ravel()
        )


def test_cached_source_parsing_is_offline_and_handles_lazy_images(tmp_path):
    """Cover both ordinary links and the lazy-loaded images used by guide sites."""
    discover = import_module(PACKAGE + ".collection.cnn_plus").discover
    sample = tmp_path / "local.html"
    sample.write_text(
        '<img src="https://questduo.com/wp-content/uploads/demo-1024x576.jpg">'
        '<img data-src="https://www.thereviewgeek.com/wp-content/uploads/2026/06/test.jpg">'
        '<img src="https://i0.wp.com/intoindiegames.com/wp-content/uploads/007-s.jpg?resize=100">'
        '<img src="https://gamersocialclub.ca/wp-content/uploads/2026/05/007-First-Light-Guide-scaled.webp">'
        '<img src="https://unknown.example/007.png">',
        encoding="utf-8",
    )
    assert set(discover(sample)) == {
        "https://questduo.com/wp-content/uploads/demo-1024x576.jpg",
        "https://www.thereviewgeek.com/wp-content/uploads/2026/06/test.jpg",
        "https://intoindiegames.com/wp-content/uploads/007-s.jpg",
    }


def test_static_gallery_export_has_english_page_and_only_reviewed_assets(tmp_path):
    """The Pages directory must work under a project subpath and exclude local caches."""
    from .make_gallery import export_site

    output = tmp_path / "site"
    export_site(output)
    page = (output / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in page
    assert '<base href="./gallery/">' in page
    assert "What did the model see?" in page
    assert (output / "gallery/gallery.js").is_file()
    assert (output / "gallery/chase.js").is_file()
    assert (output / "csv/driving.csv").is_file()
    assert 'href="../csv/driving.csv"' in page
    assert "../../../../../index.html" not in page
    assert (output / "gallery/records.js").is_file()
    assert (output / "gallery/style.css").is_file()
    assert (output / "csv/samples.csv").is_file()
    assert (output / "metrics.json").is_file()
    assert not (output / "raw").exists() and not (output / "review").exists()
    assert not list(output.rglob("*.onnx")) and not list(output.rglob("*.py"))
    assert len(list((output / "screenshots").iterdir())) == len(read_records(ROOT))
    assert len(list((output / "images").glob("*.pgm"))) == len(read_records(ROOT))
    with pytest.raises(FileExistsError):
        export_site(output)


def test_chase_gallery_uses_the_bundled_model_and_actual_hold_decisions():
    from .make_gallery import chase_replay

    script = (ROOT / "gallery/records.js").read_text(encoding="utf-8")
    saved = json.loads(script.split("const dataset = ", 1)[1].strip().removesuffix(";"))["chase"]
    result = chase_replay(read_records(ROOT))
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
