"""Check multiple HUD locations without grabbing the desktop."""

from dataclasses import replace
import json
from pathlib import Path

from PIL import Image, ImageDraw
import pytest

from src.detection import hud_capture
from src.detection.dynamic import Detector, Pack, bounds
from src.games.bridge_profiles import game_folders


AREAS = [
    {"name": "Left", "region": [0.02, 0.7, 0.25, 0.2]},
    {"name": "Right", "region": [0.73, 0.7, 0.25, 0.2]},
]


def build(tmp_path, areas=AREAS):
    """Set up two manual matches and a portable multi-region profile."""
    source = tmp_path / "profile.json"
    source.write_text(json.dumps({"detection": {"hud": {"enabled": True, "regions": areas}}}))
    return Pack(tmp_path / "user", "multi.exe", source)


def images():
    empty = Image.new("RGB", (160, 90))
    first = empty.copy()
    second = empty.copy()
    ImageDraw.Draw(first).ellipse((70, 5, 95, 72), fill="white")
    ImageDraw.Draw(second).rectangle((10, 55, 120, 75), fill="white")
    return first, second, empty


def test_portable_and_local_regions_roundtrip(tmp_path):
    pack = build(tmp_path)
    assert list(pack.region) == AREAS[0]["region"]
    assert not pack.can_switch
    pack.learn("First", "bow", images()[0])
    pack.enabled = True
    pack.feedback = replace(pack.feedback, hud_regions=pack.feedback.hud_regions[::-1])
    pack.save()
    settings = Pack(tmp_path / "user", pack.exe, tmp_path / "profile.json")
    assert [a.name for a in settings.hud_areas] == ["Right", "Left"]
    assert settings.enabled and settings.uses_icons
    assert settings.feedback.as_dict()["hud"]["regions"] == AREAS[::-1]
    assert settings.defaults.hud_regions[0].name == "Left"


@pytest.mark.parametrize("areas", [
    "bad", [None], [{}], [{"name": "", "region": [0, 0, 1, 1]}],
    [{"name": "A", "region": [False, 0, 1, 1]}],
    [{"name": "A", "region": [0, 0, float("nan"), 1]}],
    [{"name": "A", "region": [.5, 0, .7, 1]}],
    [AREAS[0], {**AREAS[1], "name": "left"}],
    [AREAS[0], {**AREAS[0], "name": "Same position"}],
])
def test_bad_locations_cannot_activate_capture(tmp_path, areas):
    with pytest.raises(ValueError):
        build(tmp_path, areas)


def test_one_decision_per_frame_follows_a_moving_icon_and_rejects_conflicts(tmp_path, monkeypatch):
    first, second, empty = images()
    pack = build(tmp_path)
    pack.learn("One", "bow", first)
    pack.learn("Two", "light_all", second)
    frames = iter([first, first, empty, first, first, empty, first, second, first, second, None])
    requested = []

    def grab(screen, exe, region=None, *, center=False):
        assert not center and region
        requested.append(list(region))
        return next(frames)

    monkeypatch.setattr(hud_capture, "grab_game", grab)
    worker = hud_capture.Monitor(pack)
    worker.sample(None, 0)
    assert worker.manager.result[0] is None
    worker.sample(None, .16)
    assert worker.manager.result[0]["preset"] == "bow" and "Right" in worker.manager.result[1]
    worker.sample(None, .32)
    assert worker.manager.result[0]["preset"] == "bow" and "Left" in worker.manager.result[1]
    worker.sample(None, .48)
    assert "conflict" in worker.manager.result[1].lower()
    worker.sample(None, 1.5)
    assert worker.manager.result[0] is None
    worker.sample(None, 1.7)
    assert worker.manager.result[0] is None and "Paused" in worker.manager.result[1]
    assert requested == [a["region"] for a in AREAS] * 5 + [AREAS[0]["region"]]


def test_model_regions_can_replace_the_legacy_region_and_follow_a_real_crop(tmp_path):
    source = game_folders()["007_first_light"]
    profile = json.loads(source.read_text(encoding="utf-8"))
    box = profile["hud"].pop("region")
    profile["hud"]["regions"] = [{"name": "Right", "region": box}, AREAS[0]]
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile))
    (tmp_path / "model.onnx").write_bytes(source.with_name("model.onnx").read_bytes())
    pack = Pack(tmp_path / "user", "multi.exe", path)
    assert [r.name for r in pack.hud_areas] == ["Right", "Left"]
    detector = Detector(pack)
    with Image.open(Path(__file__).resolve().parents[1] / "training/games/007_first_light/hud/screenshots/qd01-049.jpg") as im:
        x, y, w, h = bounds((0, 0, *im.size), box)
        crop = im.crop((x, y, x + w, y + h)).convert("RGB")
    blank = Image.new("RGB", crop.size)
    assert detector.update_regions([("Right", crop), ("Left", blank)], 0)[0] is None
    result, score = detector.update_regions([("Right", blank), ("Left", crop)], .16)
    assert result == profile["hud"]["classes"][0] and score >= .8


def test_old_personal_area_stays_in_use_after_shared_game_adds_multiple_locations(tmp_path):
    """User templates describe whole crops. Applying an unrelated classifier can silently break them."""
    old = Pack(tmp_path / "user", "multi.exe")
    old.region = [.3, .4, .11, .13]
    old.learn("First", "bow", images()[0])
    old.save()
    source = game_folders()["007_first_light"]
    profile = json.loads(source.read_text(encoding="utf-8"))
    profile["hud"]["regions"] = AREAS
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile))
    current = Pack(tmp_path / "user", old.exe, path)
    assert current.hud is None
    assert [a.region for a in current.hud_areas] == [tuple(old.region)]
    assert Detector(current).match(images()[0])[0]["name"] == "First"


def test_odd_window_dimensions_do_not_add_a_pixel_outside_the_game():
    left, top, width, height = bounds((-105, 50, 103, 83), (.5, .5, .5, .5))
    assert left + width == -2 and top + height == 133


def test_shared_hud_region_list_requires_a_primary_area(tmp_path):
    classes = [{"name": "One", "preset": "light_all"}, {"name": "Two", "preset": "off"}]
    config = {"hud": {"regions": AREAS, "classes": classes},
              "detection": {"hud": {"regions": []}}}
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="region|area|location"):
        Pack(tmp_path / "user", "multi.exe", path)
