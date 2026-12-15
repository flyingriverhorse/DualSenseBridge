"""Keep saved screenshots, split boundaries and independent labels reproducible."""

from dataclasses import replace
from io import BytesIO

from PIL import Image
import pytest

from .data import GAMES, audit, load, prepare, wheel_frames, wheel_tabs


@pytest.mark.parametrize("game", GAMES)
def test_manifests_have_distinct_images_and_independent_test_publishers(game):
    frames = load(game)
    extra = load(game, confirmation=True)
    assert {f.split for f in extra} == {"confirmation"}
    counts = audit(frames + extra)
    assert counts.pop("confirmation") == (85 if game == "metro_exodus" else 54)
    wheel = wheel_frames() if game == "red_dead_redemption_2" else []
    assert {f.path.name for f in frames + extra + wheel} == {
        p.name for p in frames[0].path.parent.glob("*.jpg")
    }
    assert counts == (
        {"train": 127, "validation": 71, "test": 212}
        if game == "metro_exodus"
        else {"train": 171, "validation": 51, "test": 72}
    )
    for split in counts:
        group = [f for f in frames if f.split == split]
        assert {f.equipment for f in group} == {"map", "unknown"}
        assert {f.menu for f in group} == {"open", "closed"}
        if game == "metro_exodus":
            assert {f.hud for f in group} == {"book", "bag", "unknown"}
    if game == "metro_exodus":
        assert any(
            f.menu == "open" and f.hud == "book" and f.equipment == "unknown" for f in frames
        )


def test_extra_wheels_are_separate_from_both_earlier_rounds():
    original = load(GAMES[1]) + load(GAMES[1], confirmation=True)
    wheels = wheel_frames()
    audit(original + wheels)
    assert len(wheels) == 193
    publishers = {}
    for frame in wheels:
        assert publishers.setdefault(frame.publisher, frame.split) == frame.split
        assert frame.page not in {f.page for f in original}
    for split, expected in (("train", 11), ("validation", 2), ("test", 26)):
        assert sum(f.menu == "open" and f.split == split for f in wheels) == expected


def test_reviewed_tab_belongs_to_an_open_wheel_only():
    rows = load(GAMES[1]) + load(GAMES[1], confirmation=True) + wheel_frames()
    tabs = wheel_tabs(rows)
    assert len(tabs) == 50
    assert sum(tab == "weapons" for tab in tabs.values()) == 22
    assert tabs["rmenu04-001.jpg"] == "weapons"
    assert tabs["iig-r-031.jpg"] == "fishing"
    assert tabs["wheel-a056.jpg"] == "horse"
    assert tabs["wheel-a019.jpg"] == "items"
    assert {r.path.name for r in rows if r.menu == "open"} == set(tabs)
    with pytest.raises(ValueError, match="missing|Unexpected"):
        wheel_tabs(rows[:2])


def test_damaged_and_mixed_manifests_are_rejected():
    rows = load("metro_exodus")
    first = rows[0]
    with pytest.raises(ValueError, match="checksum"):
        audit([replace(first, sha256="0" * 64), *rows[1:]])
    with pytest.raises(ValueError, match="uplicate"):
        audit([first, *rows])
    with pytest.raises(ValueError, match="split"):
        audit([replace(first, split="test"), *rows[1:]])


def test_preparation_preserves_aspect_ratio_and_removes_only_declared_bars():
    image = Image.new("RGB", (480, 360), "navy")
    image.paste("white", (0, 45, 480, 315))
    stream = BytesIO()
    image.save(stream, format="PNG")
    with Image.open(BytesIO(prepare(stream.getvalue(), 45))) as cropped:
        assert cropped.size == (480, 270)
        assert min(cropped.convert("L").tobytes()) > 250
    with Image.open(BytesIO(prepare(stream.getvalue(), 0))) as full:
        assert full.size == image.size
    with pytest.raises(ValueError):
        prepare(stream.getvalue(), 200)
