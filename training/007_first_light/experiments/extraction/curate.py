"""Replay duplicate filtering using the same ordered manual decisions and untouched frames."""

import csv
from pathlib import Path

import numpy as np
from PIL import Image

from src.detection.hud_cnn import icon_grid

from ..reference import data, prepare
from ..collection.cnn_collect import inventory, source


def review() -> tuple[int, int]:
    """Check that the 0.006 mean absolute distance rule accounts for every duplicate."""
    hud, _ = data.configuration(data.ROOT)
    selected = {Path(r.name).stem: r for r in data.read_records(data.ROOT)}
    with (data.ROOT / "csv" / "excluded.csv").open(encoding="utf-8", newline="") as stream:
        excluded = {row["id"]: row for row in csv.DictReader(stream)}
    with (data.ROOT / "csv" / "sources.csv").open(encoding="utf-8", newline="") as stream:
        order = {row["page"]: data.SPLITS.index(row["split"]) for row in csv.DictReader(stream)}
    rows = sorted(inventory(), key=lambda row: (order[row["page"]], row["file"]))
    grids = []
    names = []
    duplicates = 0
    for row in rows:
        if row["decision"] in ("ambiguous", "no_candidate"):
            continue
        path = source(row)
        with Image.open(path) as image:
            item = prepare.extract(image, hud["region"])
        if item is None:
            raise ValueError(f"{path.name} has no candidate.")
        grid = icon_grid(item.mask)
        if grids:
            distances = np.abs(np.stack(grids).astype(np.int16) - grid).mean((1, 2)) / 255.0
            if distances.min() <= 0.006:
                match = names[int(distances.argmin())]
                if row["decision"] != "similar_grid" or excluded[path.stem]["match"] != match:
                    raise ValueError(f"{path.name} should match {match}.")
                duplicates += 1
                continue
        accepted = selected[path.stem]
        if not np.array_equal(grid, data.read_grid(data.ROOT, accepted)):
            raise ValueError(f"{path.name} does not reproduce the selected grid.")
        names.append(accepted.name)
        grids.append(grid)
    if len(names) != len(selected):
        raise ValueError("The selection no longer matches the manifest.")
    return len(names), duplicates


if __name__ == "__main__":
    kept, discarded = review()
    print(f"Verified {kept} distinct grids, {discarded} near-duplicates.")
