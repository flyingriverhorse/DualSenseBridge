"""Copy the corresponding original frames out of a source cache without overwriting files."""

import argparse
from hashlib import sha256
from pathlib import Path

from ..collection.cnn_collect import inventory, source


def export(cache: Path, destination: Path, include_raw: bool) -> int:
    """Resolve only filenames listed in the inventory and verify the bytes before copying."""
    count = 0
    for row in inventory():
        if row["decision"] == "no_candidate" and not include_raw:
            continue
        item = source(row)
        output = destination / item.parent.name / item.name
        payload = (cache / item.name).read_bytes()
        if sha256(payload).hexdigest() != row["sha256"]:
            raise ValueError(f"{item.name} differs from the original capture.")
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            if output.read_bytes() != payload:
                raise FileExistsError(output)
        else:
            with output.open("xb") as stream:
                stream.write(payload)
        count += 1
    return count


def main() -> None:
    """Restore the screenshot folder layout from a flat local download cache."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    print(f"Verified {export(args.cache, args.destination, args.all)} originals.")


if __name__ == "__main__":
    main()
