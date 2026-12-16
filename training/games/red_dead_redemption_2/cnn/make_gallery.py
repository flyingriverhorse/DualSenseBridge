"""Rebuild the offline RDR2 visibility gallery and desktop trigger replay."""

import argparse
import csv
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from scripts.rdr2_wheel_icons import CALIBRATION
from src.controller.output import effect_from_dict
from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from src.detection.scene_cnn import prepare_rgb
from src.games.bridge_profiles import game_folders, read_profiles
from training.cli_paths import workspace_path

from .data import ROOT, SPLITS, audit, load
from .replay import detector, measure, measure_cursor, replay_inputs

CLOSED = "ppr003-005.jpg"


def sequence(manager: DetectionManager, opened: Image.Image, closed: Image.Image) -> list[str]:
    """Start each example on the neutral base profile with no previous selection."""
    manager.reset()
    trace = []
    for i, frame in enumerate((opened, opened, closed, closed)):
        manager.process(lambda **_kwargs: frame, i * 0.08)
        item = manager.output().item
        trace.append(item["preset"] if item else "off")
    return trace


def trigger_settings(names: set[str]) -> dict:
    presets = read_profiles()["_presets"]
    return {
        name: {
            side: {**presets[name][side], "bytes": effect_from_dict(presets[name][side]).hex(" ")}
            for side in ("L2", "R2")
        }
        for name in sorted(names)
    }


def collect(frames, model, manager, destination: Path) -> list[dict]:
    with (ROOT / "csv/wheel_tabs.csv").open(newline="", encoding="utf-8") as file:
        labels = {row["file"]: row for row in csv.DictReader(file)}
    anchors = {name for name, _, _ in CALIBRATION}
    wheel = manager.wheel
    if not wheel or manager.warnings:
        raise ValueError(f"Cannot replay desktop settings. {manager.warnings}")
    with Image.open(ROOT / "screenshots" / CLOSED) as source:
        closed = wheel.window_crop(source)
    (destination / "partial").mkdir(parents=True, exist_ok=True)
    records = []
    for frame in frames:
        path = frame.path
        label = labels.get(path.name, {})
        with Image.open(path) as source:
            desktop = wheel.window_crop(source)
            reading = wheel.inspect(desktop)
            trace = sequence(manager, desktop, closed) if reading.visible else []
            views = replay_inputs(source, model.config.region, partial=frame.split in SPLITS[2:])
            for view, box, image in views:
                full = view == "full"
                key = path.stem if full else f"{path.stem}-{view}"
                filename = f"{key}.png" if full else f"partial/{key}.png"
                result = model.inspect(image)
                tensor = prepare_rgb(image, model.config.input_size)
                rgb = np.rint(tensor.transpose(1, 2, 0) * 255).astype(np.uint8)
                Image.fromarray(rgb).save(destination / filename)
                records.append(
                    {
                        "id": key,
                        "file": path.name,
                        "source": frame.page,
                        "split": frame.split,
                        "label": frame.menu,
                        "view": view,
                        "box": box,
                        "input": filename,
                        "decision": "open" if result.visible else "closed",
                        "score": round(result.similarity, 8),
                        "tab": label.get("tab", ""),
                        "heading": label.get("active_heading", ""),
                        "menu_text": label.get("menu_text", ""),
                        "expected": label.get("selected_direction", ""),
                        "expected_preset": label.get("preset", ""),
                        "highlight": (reading.highlight or "") if full else "",
                        "preset": (reading.preset or "") if full else "",
                        "desktop_visible": reading.visible if full else None,
                        "calibration": path.stem in anchors,
                        "trace": trace if full else [],
                    }
                )
    return records


def build(destination: Path = ROOT) -> None:
    frames = load()
    metrics = {
        "screenshots": audit(frames),
        "visibility": measure(frames),
        "desktop": measure_cursor(frames),
    }
    model = detector(ROOT / "models")
    with TemporaryDirectory() as folder:
        pack = Pack(Path(folder), "rdr2.exe", game_folders()["red_dead_redemption_2"])
        records = collect(frames, model, DetectionManager(pack), destination / "images")
    with (destination / "csv/predictions.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        for row in records:
            writer.writerow({**row, "trace": " ".join(row["trace"])})
    effects = trigger_settings({preset for row in records for preset in row["trace"]})
    header = {"minimum": model.config.open_threshold, "closed": CLOSED, "effects": effects}
    lines = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in records]
    script = "// Generated by make_gallery.py\nconst dataset = " + json.dumps(header)[:-1]
    script += ', "items": [\n' + ",\n".join(lines) + "\n]};\n"
    (destination / "gallery/records.js").write_text(script, encoding="utf-8", newline="\n")
    (destination / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"Saved {len(records)} model inputs and {sum(bool(r['trace']) for r in records)} wheel sequences."
    )


def export_site(destination: Path, *, portal: bool = False) -> None:
    """Create a standalone gallery with only the files needed by its viewer."""
    destination.mkdir(parents=True)
    for folder in ("gallery", "csv", "screenshots"):
        (destination / folder).mkdir()
    build(destination)
    for asset in (
        "gallery/gallery.js",
        "gallery/style.css",
        "csv/frames.csv",
        "csv/wheel_tabs.csv",
    ):
        copyfile(ROOT / asset, destination / asset)
    for row in load():
        copyfile(row.path, destination / "screenshots" / row.path.name)
    html = (ROOT / "gallery/index.html").read_text(encoding="utf-8")
    html = html.replace("<head>", '<head>\n  <base href="./gallery/">', 1)
    html = html.replace(
        'href="../../../../../index.html"', 'href="../../index.html"' if portal else "hidden"
    )
    (destination / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    cv2.setNumThreads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", help="Build a gallery under the current directory")
    args = parser.parse_args()
    if args.pages is not None:
        export_site(workspace_path(parser, args.pages))
    else:
        build()
