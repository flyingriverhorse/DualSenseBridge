"""Replay the reviewed weapon swap with both readers and each reader on its own."""

import argparse
from base64 import b64encode
from dataclasses import replace
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from src.detection.dynamic import Pack, bounds
from src.detection.manager import DetectionManager
from training.cli_paths import workspace_path
from training.gallery_site import gallery_html

from .replay import PROFILE

ROOT = Path(__file__).resolve().parent
FRAMES = range(1800, 2006, 5)
FPS = 60


def session(local: Path, mode: str) -> DetectionManager:
    pack = Pack(local, "re9.exe", PROFILE)
    if mode == "shortcut":
        pack.feedback = replace(pack.feedback, hud=False)
    elif mode == "hud":
        pack.feedback = replace(
            pack.feedback, shortcuts=replace(pack.feedback.shortcuts, enabled=False)
        )
    manager = DetectionManager(pack)
    if manager.warnings:
        raise ValueError(manager.warnings)
    return manager


def replay() -> dict:
    # Store each stable decision once across all frames and reader modes.
    decisions: list[dict] = []
    records = []
    with TemporaryDirectory() as local:
        sessions = {mode: session(Path(local), mode) for mode in ("both", "shortcut", "hud")}
        combined = sessions["both"]
        if not combined.shortcuts or not combined.detector or not combined.detector.model:
            raise ValueError("Both shortcut and equipped HUD readers are required")
        for frame in FRAMES:
            filename = f"swap-{frame}.webp"
            with Image.open(ROOT / "screenshots" / filename) as source:
                image = source.convert("RGB")

            def grab(region: tuple) -> Image.Image:
                x, y, w, h = bounds((0, 0, *image.size), region)
                return image.crop((x, y, x + w, y + h))

            # Show both raw observations even while the manager ignores a stale equipped icon.
            overlay = grab(combined.settings.shortcuts.region)
            shortcut = combined.shortcuts.inspect(overlay)
            located = combined.shortcuts.layout.locate(overlay)
            hud, score = combined.detector.match(grab(combined.hud_areas[0].region))
            now = frame / FPS
            results = {}
            for mode, manager in sessions.items():
                manager.process(grab, now)
                decision = manager.output()
                result = {
                    "status": decision.status.split(" · match ")[0],
                    "item": decision.item,
                    "waiting": now < manager.hud_after,
                }
                if result not in decisions:
                    decisions.append(result)
                results[mode] = decisions.index(result)
            records.append(
                {
                    "image": filename,
                    "time": round(now, 3),
                    "shortcut": shortcut.choice.name if shortcut and shortcut.choice else None,
                    "position": shortcut.position if shortcut else None,
                    "tile": png(cv2.imencode(".png", located[1])[1].tobytes()) if located else None,
                    "correlation": round(shortcut.score, 4) if shortcut else None,
                    "hud": hud["name"] if hud else None,
                    "confidence": round(score, 4) if hud else None,
                    "results": results,
                }
            )
    return {"decisions": decisions, "frames": records}


def png(data: bytes) -> str:
    return "data:image/png;base64," + b64encode(data).decode("ascii")


def weapons(profile: dict) -> list[dict]:
    """Pair each HUD class with a representative training input and its actual shortcut tiles."""
    classes = profile["hud"]["classes"]
    rows: dict[str, dict] = {item["name"]: dict(item, tiles=[]) for item in classes}
    with np.load(ROOT / "hud/review.npz", allow_pickle=False) as samples:
        if samples["names"].tolist() != list(rows):
            raise ValueError("The reviewed labels must match the installed class order")
        grids, labels = samples["grids"], samples["labels"]
    for index, row in enumerate(rows.values()):
        group = grids[labels == index]
        distances = np.abs(group - group.mean(axis=0)).sum(axis=(1, 2))
        example = group[distances.argmin()]
        row["input"] = png(cv2.imencode(".png", example)[1].tobytes())
    for sample in profile["detection"]["shortcuts"]["samples"]:
        row = rows[sample["name"]]
        if sample["preset"] != row["preset"]:
            raise ValueError(f"Inconsistent preset for {sample['name']}")
        path = (PROFILE.parent / sample["image"]).resolve()
        if path.parent != (PROFILE.parent / "visuals").resolve() or path.suffix != ".png":
            raise ValueError("Only reviewed shortcut PNGs can be exported")
        row["tiles"].append(png(path.read_bytes()))
    return list(rows.values())


def build(destination: Path = ROOT) -> None:
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    data = {
        "shortcutRegion": profile["detection"]["shortcuts"]["region"],
        "hudRegion": profile["hud"]["region"],
        "weapons": weapons(profile),
        **replay(),
    }
    # Keep one record per line so a single changed frame produces a local diff.
    sections = []
    for key, entries in data.items():
        rows = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in entries]
        sections.append(f'  "{key}": [\n    ' + ",\n    ".join(rows) + "\n  ]")
    script = (
        "// Generated by make_gallery.py\nconst dataset = {\n" + ",\n".join(sections) + "\n};\n"
    )
    (destination / "gallery/records.js").write_text(script, encoding="utf-8", newline="\n")


def export_site(destination: Path, *, portal: bool = False) -> None:
    """Publish only the replay, its reviewed stills and the browser interface."""
    destination.mkdir(parents=True)
    (destination / "gallery").mkdir()
    (destination / "screenshots").mkdir()
    build(destination)
    for asset in ("gallery/gallery.js", "gallery/style.css"):
        copyfile(ROOT / asset, destination / asset)
    for frame in FRAMES:
        asset = f"screenshots/swap-{frame}.webp"
        copyfile(ROOT / asset, destination / asset)
    html = gallery_html(ROOT / "gallery", portal=portal)
    (destination / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    cv2.setNumThreads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", help="Export the standalone viewer to a new directory")
    args = parser.parse_args()
    if args.pages is None:
        build()
    else:
        export_site(workspace_path(parser, args.pages))
