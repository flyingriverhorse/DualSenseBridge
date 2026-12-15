"""Keep saved screenshots, split boundaries and independent labels reproducible."""

from dataclasses import replace
from io import BytesIO

from PIL import Image
import pytest

from .data import GAMES, audit, load, prepare


@pytest.mark.parametrize("game", GAMES)
def test_manifests_have_distinct_images_and_independent_test_publishers(game):
    frames = load(game)
    extra = load(game, confirmation=True)
    assert {f.split for f in extra} == {"confirmation"}
    counts = audit(frames + extra)
    assert counts.pop("confirmation") == (85 if game == "metro_exodus" else 54)
    assert {f.path.name for f in frames + extra} == {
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
