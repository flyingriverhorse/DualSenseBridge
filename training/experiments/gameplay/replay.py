"""Score held-out gameplay and replay item transitions through the real desktop manager."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from PIL import Image

from src.detection.dynamic import bounds, Pack
from src.detection.manager import DetectionManager
from src.detection.radial import RadialDetector
from src.games.vision import RadialMenu
from training.first_person.data import read_crop
from .data import Frame, GAMES, ROOT, audit, load
from .tasks import Task, selected

# Chosen from the train/validation sets only. These references compare the same
# edge matcher against very different overlay shapes.
REFERENCES = {
    "metro_exodus": ("ppmv-063", (0.0535, 0.7623, 0.093, 0.1653), 0.32),
    "red_dead_redemption_2": ("pprf-006", (0.311, 0.213, 0.378, 0.66), 0.48),
}
# A closed gameplay view and a held map. Try every real open test menu between them.
SCENES = {
    "metro_exodus": ("psu-001", "psu-036"),
    "red_dead_redemption_2": ("sh-trail-005", "sh-trail-009"),
}


def create_profile(game: str, jobs: list[Task]) -> dict:
    """Describe a replay-only profile. A local prompt is never an equipped item."""
    sections = {}
    for job in jobs:
        if job.name == "hud":
            continue
        config = {
            "enabled": True,
            "region": list(job.region),
            "input_size": list(job.size),
            "model": f"{job.name}.onnx",
        }
        if job.name == "equipment":
            config["classes"] = [{"name": "Held map", "preset": "investigate"}]
            config["confidence"] = job.confidence
            sections["equipment"] = config
        elif job.name == "menu":
            config["open_threshold"] = job.confidence
            sections["radial"] = config
    if set(sections) != {"equipment", "radial"}:
        raise ValueError(f"{game} needs both a map and a menu model.")
    return {
        "_exe": ["offline.exe"],
        "preset": "light_all",
        "detection": {"hud": {"enabled": False}, **sections},
    }


def crop(image: Image.Image, region: tuple = (), *, center: bool = False) -> Image.Image:
    """Supply the same region a capture call would return from a game window."""
    if center:
        w = h = min(image.size)
        x, y = (image.width - w) // 2, (image.height - h) // 2
    else:
        x, y, w, h = bounds((0, 0, *image.size), region)
    return image.crop((x, y, x + w, y + h)).convert("RGB")


def summarize(labels: tuple[str, ...], expected: list[str], predicted: list[str]) -> dict:
    """Keep class counts visible so rare menu sightings cannot hide behind accuracy."""
    matrix = {actual: dict.fromkeys(labels, 0) for actual in labels}
    for actual, guess in zip(expected, predicted, strict=True):
        matrix[actual][guess] += 1
    fallback = labels[-1]
    return {
        "total": len(expected),
        "correct": sum(matrix[k][k] for k in labels),
        "false_activations": sum(matrix[fallback].values()) - matrix[fallback][fallback],
        "confusion": matrix,
    }


def output_state(manager: DetectionManager) -> tuple[str, bool]:
    """Fail loudly if any model becomes unavailable during replay."""
    if manager.warnings:
        raise ValueError(manager.warnings)
    decision = manager.output()
    held = "map" if decision.item and decision.item["name"] == "Held map" else "unknown"
    return held, decision.suspend_buttons


def run_sequence(
    game: str,
    frames: list[Frame],
    manager: DetectionManager,
    *,
    scenes: tuple[str, str] | None = None,
) -> list[dict]:
    """Build controlled sequences from stills. Repeated observations only test timing."""
    keyed = {frame.path.stem: frame for frame in frames}
    extra = {
        "metro_exodus": ("et-m-002", "mvt04-001"),
        "red_dead_redemption_2": ("rvid05-001", "rxt01-001"),
    }
    fixtures = extra if frames[0].split == "confirmation" else SCENES
    idle, held = (keyed[name] for name in (scenes or fixtures[game]))
    if idle.equipment != "unknown" or held.equipment != "map":
        raise ValueError("Check sequence labels.")
    log = []
    for menu in frames:
        if menu.menu != "open":
            continue
        manager.reset()
        # The first closed image confirms nothing. On the second closed image,
        # item recognition resumes and needs a second matching map observation.
        steps = [
            (0.0, idle, False, "unknown"),
            (0.1, idle, False, "unknown"),
            (0.2, menu, True, "unknown"),
            (0.3, held, True, "unknown"),
            (0.4, held, False, "unknown"),
            (0.5, held, False, "map"),
            (0.6, menu, True, "map"),
            (0.7, idle, True, "map"),
            (0.8, idle, False, "map"),
            (1.9, idle, False, "unknown"),
        ]
        for now, frame, expected_pause, expected_item in steps:
            with Image.open(frame.path) as image:
                manager.process(lambda region: crop(image, region), now)
            item, paused = output_state(manager)
            log.append(
                {
                    "case": menu.path.name,
                    "seconds": now,
                    "frame": frame.path.name,
                    "paused": paused,
                    "expected_pause": expected_pause,
                    "held": item,
                    "expected_item": expected_item,
                    "passed": item == expected_item and paused == expected_pause,
                }
            )
    return log


def observe(
    game: str,
    frames: list[Frame],
    rows: list[Frame],
    models: Path,
    jobs: list[Task],
    manager: DetectionManager,
) -> list[dict]:
    """Score each independent frame, including outlines and combined runtime decisions."""
    key, area, threshold = REFERENCES[game]
    example = next(f for f in frames if f.path.stem == key and f.split == "train")
    reference = RadialDetector(
        RadialMenu(enabled=True, region=area, open_threshold=threshold),
        read_crop(example.path, area),
    )
    geometry = RadialDetector(RadialMenu(enabled=True))
    networks = {job.name: job.model(models) for job in jobs}
    records = []
    for frame in rows:
        record = {"file": frame.path.name}
        with Image.open(frame.path) as image:
            for job in jobs:
                guess, score = job.predict(networks[job.name], crop(image, job.region))
                record[job.name] = job.label(frame)
                record[f"{job.name}_prediction"] = guess
                record[f"{job.name}_score"] = f"{score:.6f}"
            for name, reading in (
                ("geometry", geometry.inspect(crop(image, center=True))),
                ("reference", reference.inspect(crop(image, area))),
            ):
                record[f"{name}_prediction"] = "open" if reading.visible else "closed"
                record[f"{name}_score"] = f"{reading.similarity:.6f}"
            manager.reset()
            for now in (0.0, 0.1):
                manager.process(lambda region: crop(image, region), now)
            item, paused = output_state(manager)
            record["runtime_prediction"] = item
            if paused != (record["menu_prediction"] == "open"):
                raise ValueError(f"Different menu decision in replay for {frame.path.name}")
        records.append(record)
    return records


def replay(
    game: str, models: Path, *, confirmation: bool = False
) -> tuple[dict, list[dict], list[dict]]:
    """Evaluate the test split and the timing fixtures without accessing real settings."""
    frames = load(game)
    rows = (
        load(game, confirmation=True) if confirmation else [f for f in frames if f.split == "test"]
    )
    audit(frames + rows if confirmation else frames)
    jobs = selected(game, models)
    profile = create_profile(game, jobs)
    if json.loads((models / "profile.json").read_text(encoding="utf-8")) != profile:
        raise ValueError(f"{game} profile does not match the recorded training settings.")
    with TemporaryDirectory() as temp:
        pack = Pack(Path(temp), "offline.exe", models / "profile.json")
        manager = DetectionManager(pack)
        records = observe(game, frames, rows, models, jobs, manager)
        steps = run_sequence(game, rows, manager)
    measurements = {job.name: (job.name, job.labels) for job in jobs}
    measurements.update(
        geometry=measurements["menu"],
        reference=measurements["menu"],
        runtime=measurements["equipment"],
    )
    summary = {}
    for key, (target, labels) in measurements.items():
        truth = [r[target] for r in records]
        predictions = [r[key + "_prediction"] for r in records]
        summary[key] = summarize(labels, truth, predictions)
    summary["sequences"] = {
        "cases": len(steps) // 10,
        "steps": len(steps),
        "correct": sum(step["passed"] for step in steps),
    }
    return summary, records, steps


def save(folder: Path, report: dict, records: list[dict], steps: list[dict]) -> None:
    """Keep summary metrics, per-frame predictions and the event trace together."""
    (folder / "csv").mkdir(parents=True, exist_ok=False)
    (folder / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    for key, rows in (("predictions", records), ("sequences", steps)):
        if not rows:
            continue
        with (folder / f"csv/{key}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, help="Directory holding custom game runs")
    parser.add_argument("--layout-jitter", action="store_true", help="Select the second experiment")
    parser.add_argument(
        "--confirmation", action="store_true", help="Use the fresh set of screenshots"
    )
    parser.add_argument(
        "--output", type=Path, help="Write per-frame predictions under a fresh folder"
    )
    parser.add_argument(
        "--check", action="store_true", help="Require the recorded confusion matrices"
    )
    args = parser.parse_args()
    cv2.setNumThreads(1)
    for game in GAMES:
        base = ROOT / game
        if args.layout_jitter:
            base = base / "layout_jitter"
        result = "confirmation" if args.confirmation else "evaluation"
        run = args.models / game if args.models else base
        report, records, steps = replay(game, run / "models", confirmation=args.confirmation)
        print(game)
        for key, metrics in report.items():
            total = metrics.get("total", metrics.get("steps"))
            print(f"  {key}: {metrics['correct']}/{total}", metrics.get("confusion", ""))
        if args.output:
            save(args.output / game / result, report, records, steps)
        if args.check:
            path = base / result / "summary.json"
            if report != json.loads(path.read_text(encoding="utf-8")):
                raise SystemExit(f"New {game} results differ from {path}.")
