"""Regression tests for the development-only dataset and ONNX export pipeline."""

from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from training.prepare import prepare
from training.train import Sample, build, read_samples, train


def test_prepare_retains_aspect_and_refuses_overwrite(tmp_path):
    """The compact file contains only grayscale coverage, never the source frame."""
    icon = tmp_path / "icon.png"
    pixels = np.zeros((40, 120), dtype=np.uint8)
    pixels[:20] = 255
    Image.fromarray(pixels).save(icon)
    output = tmp_path / "images" / "sample.pgm"
    assert prepare(icon, output) == 3.0
    with Image.open(output) as image:
        assert image.size == (6, 4)
        assert image.getpixel((0, 0)) == 255 and image.getpixel((0, 3)) == 0
    with pytest.raises(FileExistsError):
        prepare(icon, output)


@pytest.mark.parametrize(
    "record",
    [
        "../outside.pgm,1,preset,train",
        "bad.pgm,0,preset,train",
        "bad.pgm,1,unknown,train",
        "bad.pgm,1,preset,typo",
    ],
)
def test_bad_manifest_rows_fail_before_loading_images(tmp_path, record):
    """Refuse unsupported labels and paths before reading a grid."""
    (tmp_path / "samples.csv").write_text("image,aspect,preset,split\n" + record)
    with pytest.raises(ValueError):
        read_samples(tmp_path, ["preset"])


def test_no_check_samples_in_training():
    """Passing a check example directly to the fitting step must fail."""
    with pytest.raises(ValueError, match="only training"):
        train([Sample("test.pgm", "one", "check", np.zeros(25))], ["one", "two"])


def test_duplicate_grid_cannot_cross_splits(tmp_path):
    """Prevent reporting a training vector as an independent check."""
    (tmp_path / "images").mkdir()
    Image.new("L", (6, 4)).save(tmp_path / "images" / "example.pgm")
    (tmp_path / "samples.csv").write_text(
        "image,aspect,preset,split\nexample.pgm,2,one,train\nexample.pgm,2,one,check\n"
    )
    with pytest.raises(ValueError, match="duplicate"):
        read_samples(tmp_path, ["one"])


@pytest.mark.parametrize("folder", sorted(Path(__file__).parent.glob("*/samples.csv")))
def test_export_matches_committed_weights(folder):
    """Train every registered dataset and check its ONNX artifact without replacing it."""
    build(folder.parent.name, check=True)
