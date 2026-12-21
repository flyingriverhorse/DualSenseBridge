"""Check the local weapon swap replay against the active desktop profile."""

import json
from pathlib import Path

import pytest

from training.resident_evil_requiem import make_gallery as gallery


def records(root: Path) -> dict:
    script = (root / "gallery/records.js").read_text(encoding="utf-8")
    return json.loads(script.split("const dataset = ", 1)[1].strip().removesuffix(";"))


def test_shortcut_and_equipped_coverage():
    profile = json.loads(gallery.PROFILE.read_text(encoding="utf-8"))
    data = records(gallery.ROOT)
    assert data["hudRegion"] == profile["hud"]["region"]
    assert data["shortcutRegion"] == profile["detection"]["shortcuts"]["region"]
    rows = data["weapons"]
    assert len(rows) == 18
    assert {row["name"] for row in rows if not row["tiles"]} == {"Matilda IMP", "Ghost Grudge"}
    assert sum(len(row["tiles"]) for row in rows) == 17
    assert [{"name": r["name"], "preset": r["preset"]} for r in rows] == profile["hud"]["classes"]
    assert [r["tiles"] for r in rows] == [r["tiles"] for r in gallery.weapons(profile)]


def test_replay_matches_desktop_and_exports_only_reviewed_frames(tmp_path):
    output = tmp_path / "viewer"
    gallery.export_site(output)
    local = records(gallery.ROOT)["frames"]
    frames = records(output)["frames"]
    assert len(frames) == len(local) == 42
    assert {file.name for file in (output / "screenshots").iterdir()} == {
        record["image"] for record in frames
    }
    for saved, fresh in zip(local, frames, strict=True):
        for key in ("image", "time", "position", "shortcut", "hud", "results"):
            assert saved[key] == fresh[key]
        for key in ("confidence", "correlation"):
            if saved[key] is not None:
                assert saved[key] == pytest.approx(fresh[key], abs=0.001)
    old = frames[6]
    assert old["time"] == 30.5
    assert old["results"]["both"]["waiting"]
    assert old["results"]["both"]["item"]["name"] == old["shortcut"] == "MSBG 500"
    assert old["results"]["hud"]["item"]["name"] == old["hud"] == "Alligator Snapper"
    assert frames[13]["results"]["shortcut"]["item"]["name"] == "Gal"
    assert frames[13]["results"]["both"]["item"]["preset"] == "gun_auto"
    assert frames[-1]["hud"] is None and frames[-1]["shortcut"] is None
    assert frames[-1]["results"]["both"]["item"]["name"] == "Gal"
    with pytest.raises(FileExistsError):
        gallery.export_site(output)
