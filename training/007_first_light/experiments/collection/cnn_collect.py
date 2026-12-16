"""Audit the 007 inventory locally or restore absent, unselected source frames on request."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re
import time
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ..reference import data

HOSTS = {
    "questduo.com",
    "intoindiegames.com",
    "raiderking.com",
    "gamersocialclub.ca",
    "www.powerpyx.com",
    "static.allthings.how",
    "www.thereviewgeek.com",
    "interfaceingame.com",
}
FOLDERS = {
    "kept": "screenshots",
    "no_candidate": "raw",
    "ambiguous": "review",
    "similar_grid": "review",
    "repeated_frame": "review",
}


class NoRedirect(HTTPRedirectHandler):
    """Do not follow an inventory link to another host or an arbitrary redirect target."""

    def redirect_request(self, *_args, **_kwargs):
        """Decline all redirects so the original address must serve the expected bytes."""
        return None


def inventory() -> list[dict[str, str]]:
    """Read the fixed list of unique source frames without rediscovering the web pages."""
    with (data.ROOT / "csv" / "inventory.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def source(row: dict[str, str]) -> Path:
    """Resolve the reviewed file locally and never accept relative paths in the manifest."""
    if not re.fullmatch(r"[a-z0-9_-]+\.(jpg|jpeg|webp|png)", row["file"]):
        raise ValueError("Invalid source filename")
    return data.ROOT / FOLDERS[row["decision"]] / row["file"]


def restore(row: dict[str, str]) -> None:
    """Download only a missing raw file matching the fixed URL and expected SHA-256."""
    path = source(row)
    url = urlparse(row["url"])
    if row["decision"] != "no_candidate" or url.scheme != "https" or url.netloc not in HOSTS:
        raise ValueError(f"{path.name} is not a restorable raw frame")
    request = Request(
        row["url"], headers={"User-Agent": "DualSenseBridge/0.4 (local screenshot research)"}
    )
    with build_opener(NoRedirect()).open(request, timeout=15) as response:
        payload = response.read(9_000_001)
    if len(payload) > 9_000_000 or sha256(payload).hexdigest() != row["sha256"]:
        raise ValueError(f"{path.name} has changed at its origin.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(payload)


def verify(include_raw: bool = False, restore_missing: bool = False) -> int:
    """Validate the stored sources. Network access is disabled unless expressly requested."""
    checked = 0
    for row in inventory():
        if row["decision"] == "no_candidate" and not include_raw:
            continue
        path = source(row)
        if not path.is_file() and restore_missing and row["decision"] == "no_candidate":
            time.sleep(0.5)
            restore(row)
        if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"{path.name} does not match the inventory.")
        checked += 1
    return checked


def main() -> None:
    """Default to an entirely offline check of the tracked review material."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Include the untracked raw cache")
    parser.add_argument(
        "--restore-raw", action="store_true", help="Download missing raw images by SHA-256"
    )
    args = parser.parse_args()
    print(f"Verified {verify(args.all or args.restore_raw, args.restore_raw)} original frames.")


if __name__ == "__main__":
    main()
