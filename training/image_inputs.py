"""Read training images with the same region geometry as desktop capture."""

from pathlib import Path

from PIL import Image

from src.detection.dynamic import bounds


def read_crop(path: Path, region: tuple) -> Image.Image:
    """Extract the same game rectangle at each source resolution."""
    with Image.open(path) as image:
        x, y, w, h = bounds((0, 0, *image.size), region)
        return image.crop((x, y, x + w, y + h)).convert("RGB")
