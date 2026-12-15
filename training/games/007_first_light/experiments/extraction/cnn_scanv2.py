"""Recreate v2 review sheets and compare both extractors on identical local frames."""

import argparse
from collections import Counter
import json
from pathlib import Path

from PIL import Image

from src.detection.hud_cnn import candidate
from src.games.first_light_007 import legacy_mask, original_region

from ..collection.cnn_collect import inventory, source
from .cnn_scan import sheet


def compare(output: Path | None, include_raw: bool) -> dict[str, int]:
    """Use one decoder for both extractors. Counts represent proposals, not accuracy."""
    counts: Counter[str] = Counter()
    matches = []
    for row in inventory():
        if not include_raw and row["decision"] == "no_candidate":
            continue
        path = source(row)
        with Image.open(path) as image:
            rgb = original_region(image)
        old = legacy_mask(rgb)
        current = candidate(rgb)
        if (current is None) != (row["decision"] == "no_candidate"):
            raise ValueError(f"Different selection for {path.name}")
        counts["frames"] += 1
        counts["v1"] += int(old is not None)
        counts["v2"] += int(current is not None)
        counts["both"] += int(old is not None and current is not None)
        if current:
            counts[f"threshold_{current.threshold}"] += 1
            matches.append((path.stem, current.mask))
    if output:
        for group in ("ah", "extra", "gsc", "iface", "pp", "qd0", "qd1", "rk", "rg"):
            subset = [row for row in matches if row[0].startswith(group)]
            for i in range(0, len(subset), 136):
                sheet(subset[i : i + 136], output / f"v2-{group}-{i // 136}.png")
        (output / "counts.json").write_text(
            json.dumps(counts, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    return dict(counts)


def main() -> None:
    """Regenerate the reviewed contact sheets and optionally audit all screened frames."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Include the 1550 raw non-candidates")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(compare(args.output, args.all))


if __name__ == "__main__":
    main()
