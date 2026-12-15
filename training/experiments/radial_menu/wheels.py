"""Replay the three RDR2 wheel detectors on complete and partially cropped screens."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from PIL import Image

from src.detection.dynamic import Pack
from src.detection.manager import DetectionManager
from ..gameplay.data import ROOT, WHEEL_GAME, Frame, audit, load, wheel_frames, wheel_tabs
from ..gameplay.replay import create_profile, crop, output_state, run_sequence, summarize
from ..gameplay.tasks import Task, selected

BASE = ROOT / WHEEL_GAME
REVISED = BASE / "layout_jitter" / "models"
STUDY = BASE / "wheel_study"


def development() -> list[Frame]:
    """The extra confirmation pages never participate in training or selection."""
    return [f for f in load(WHEEL_GAME) + wheel_frames() if f.split in ("train", "validation")]


def partial_views() -> dict[str, tuple[float, float, float, float]]:
    """Simulate four different incomplete captures before applying the profile rectangle."""
    return {
        "left_cut": (0.18, 0.075, 0.74, 0.87),
        "right_cut": (0.08, 0.075, 0.74, 0.87),
        "top_cut": (0.10, 0.14, 0.80, 0.82),
        "centered": (0.07, 0.05, 0.86, 0.90),
    }


def partial_predictions(job: Task, model, image: Image.Image) -> dict[str, str]:
    """Keep simulated views separate from independent full-frame measurements."""
    return {
        name: job.predict(model, crop(crop(image, view), job.region))[0]
        for name, view in partial_views().items()
    }


def save_table(path: Path, records: list[dict]) -> None:
    """Store readable statistics and per-frame output in a dedicated csv directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def group_report(rows: list[dict], cuts: list[dict], steps: list[dict]) -> dict:
    """Count full screenshots once, then break down menu recall by the reviewed heading."""
    labels = ("open", "closed")
    result = {}
    versions = ("original", "revised", "expanded")
    for run in versions:
        result[run] = summarize(labels, [r["menu"] for r in rows], [r[run] for r in rows])
    result["by_tab"] = {}
    for tab in sorted({r["tab"] for r in rows if r["tab"]}):
        matches = [r for r in rows if r["tab"] == tab]
        result["by_tab"][tab] = {
            "total": len(matches),
            **{name: sum(r[name] == "open" for r in matches) for name in versions},
        }
    result["simulated_crops"] = {
        run: summarize(labels, [r["menu"] for r in cuts], [r[run] for r in cuts])
        for run in ("revised", "expanded")
    }
    result["sequences"] = {"steps": len(steps), "correct": sum(s["passed"] for s in steps)}
    result["runtime"] = summarize(
        ("map", "unknown"), [r["equipment"] for r in rows], [r["runtime"] for r in rows]
    )
    return result


def measure(models: Path) -> tuple[dict, dict[str, list[dict]]]:
    """Evaluate the frozen models and check the new profile with the desktop manager."""
    folders = {"original": BASE / "models", "revised": REVISED, "expanded": models}
    jobs = {name: selected(WHEEL_GAME, folder) for name, folder in folders.items()}
    config = create_profile(WHEEL_GAME, jobs["expanded"])
    manifest = models / "profile.json"
    if json.loads(manifest.read_text(encoding="utf-8")) != config:
        raise ValueError("Unexpected wheel replay profile.")
    if (models / "equipment.onnx").read_bytes() != (REVISED / "equipment.onnx").read_bytes():
        raise ValueError("The study must keep the previous held-map model.")
    equipment = jobs["expanded"][0]
    map_net = equipment.model(models)
    menus = {name: (jobs[name][1], jobs[name][1].model(folder)) for name, folder in folders.items()}
    original = load(WHEEL_GAME)
    extra = load(WHEEL_GAME, confirmation=True)
    wheels = wheel_frames()
    all_frames = original + extra + wheels
    audit(all_frames)
    tabs = wheel_tabs(all_frames)
    groups = {
        "test": [r for r in original if r.split == "test"],
        "confirmation": extra,
        "additional": [r for r in wheels if r.split == "test"],
    }
    report = {}
    tables: dict[str, list[dict]] = {"predictions": [], "crops": [], "sequences": []}
    with TemporaryDirectory() as temp:
        manager = DetectionManager(Pack(Path(temp), "offline.exe", manifest))
        for name, group in groups.items():
            rows, cuts = [], []
            for frame in group:
                record = {
                    "file": frame.path.name,
                    "group": name,
                    "menu": frame.menu,
                    "tab": tabs.get(frame.path.name, ""),
                    "equipment": frame.equipment,
                }
                with Image.open(frame.path) as source:
                    partial = {}
                    for run, (job, network) in menus.items():
                        guess, score = job.predict(network, crop(source, job.region))
                        record[run] = guess
                        record[run + "_score"] = f"{score:.6f}"
                        if run != "original":
                            partial[run] = partial_predictions(job, network, source)
                    for view in partial_views():
                        cuts.append(
                            {
                                "file": frame.path.name,
                                "group": name,
                                "view": view,
                                "menu": frame.menu,
                                **{run: values[view] for run, values in partial.items()},
                            }
                        )
                    held, score = equipment.predict(map_net, crop(source, equipment.region))
                    record["equipment_prediction"] = held
                    record["equipment_score"] = f"{score:.6f}"
                    manager.reset()
                    for now in (0.0, 0.1):
                        manager.process(lambda area: crop(source, area), now)
                    item, paused = output_state(manager)
                    if paused != (record["expanded"] == "open"):
                        raise ValueError(f"Desktop pause mismatch on {frame.path.name}")
                    record["runtime"] = item
                rows.append(record)
            scenes = ("wheel-b034", "wheel-c082") if name == "additional" else None
            steps = run_sequence(WHEEL_GAME, group, manager, scenes=scenes)
            report[name] = group_report(rows, cuts, steps)
            tables["predictions"].extend(rows)
            tables["crops"].extend(cuts)
            tables["sequences"].extend(steps)
    return report, tables


def review(folder: Path, *, check: bool) -> dict:
    """Save a fresh measurement or compare all predictions against the archived run."""
    output = folder / "evaluation"
    report, tables = measure(folder / "models")
    path = output / "summary.json"
    if check:
        if report != json.loads(path.read_text(encoding="utf-8")):
            raise ValueError("Wheel report has changed.")
        for name, rows in tables.items():
            with (output / "csv" / f"{name}.csv").open(newline="", encoding="utf-8") as file:
                for row, expected in zip(rows, csv.DictReader(file), strict=True):
                    for key, value in row.items():
                        if key.endswith("_score"):
                            if abs(float(value) - float(expected[key])) > 0.0001:
                                raise ValueError(f"Score changed in {name} at {key}")
                        elif str(value) != expected[key]:
                            raise ValueError(f"Decision changed in {name} at {key}")
    else:
        output.mkdir(exist_ok=False)
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
        for name, rows in tables.items():
            save_table(output / "csv" / f"{name}.csv", rows)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify the archived replay")
    mode.add_argument("--study", type=Path, help="Fresh study containing models/")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    results = review(STUDY if args.check else args.study, check=args.check)
    for name, group in results.items():
        print(name, group["expanded"], group["by_tab"], group["sequences"])
