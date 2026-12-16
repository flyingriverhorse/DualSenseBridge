"""Exercise the saved review tools and teaching material without internet or PyTorch."""

from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

import pytest

from .data import ROOT, read_records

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
