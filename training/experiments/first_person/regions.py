"""Compare three Metro map crops, holding the data, network and threshold fixed."""

import argparse
import csv
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2

from ..gameplay.data import ROOT, Frame, audit, load
from ..gameplay.replay import summarize
from ..gameplay.tasks import Task, selected

GAME = "metro_exodus"
# The revised run kept the original map weights and records all task fields.
REFERENCE = ROOT / GAME / "layout_jitter" / "models"
REPLAY = Path(__file__).with_name("metro_exodus")


def regions() -> dict[str, Task]:
    """Move one crop down without also changing its width, height or resolution."""
    wide = selected(GAME, REFERENCE)[0]
    return {
        "wide": wide,
        "middle": replace(wide, region=(0.20, 0.275, 0.60, 0.45)),
        "lower": replace(wide, region=(0.20, 0.55, 0.60, 0.45)),
    }


def save(path: Path, data: dict) -> None:
    """Write a portable, human-readable experiment record."""
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def fit_region(job: Task, rows: list[Frame], folder: Path, device: str, epochs: int) -> dict:
    """Train one crop variant without retuning the reference confidence threshold."""
    from ..gameplay.train import fit

    folder.mkdir()
    report = fit(job, rows, folder, device, epochs, fixed_threshold=True)
    report.pop("scores")
    return report


def models(folder: Path) -> dict:
    """Validate metadata and load the external reference and two local networks."""
    trained = json.loads((folder / "training.json").read_text(encoding="utf-8"))["results"]
    networks = {}
    for key, job in regions().items():
        source = REFERENCE if key == "wide" else folder / key
        settings = trained[key]
        digest = sha256((source / "equipment.onnx").read_bytes()).hexdigest()
        if settings["model_sha256"] != digest or settings["task"] != json.loads(
            json.dumps(asdict(job))
        ):
            raise ValueError(f"Unexpected model or settings for {key}")
        networks[key] = job.model(source)
    return networks


def measure(folder: Path) -> tuple[dict, list[dict]]:
    """Replay the same held-out images for each region. Count each screenshot once."""
    frames = load(GAME) + load(GAME, confirmation=True)
    audit(frames)
    jobs = regions()
    networks = models(folder)
    details = []
    splits = ("test", "confirmation")
    for frame in frames:
        if frame.split not in splits:
            continue
        row = {"file": frame.path.name, "split": frame.split, "expected": frame.equipment}
        for key, job in jobs.items():
            label, score = job.predict(networks[key], job.crop(frame))
            row[key] = label
            row[f"{key}_score"] = f"{score:.6f}"
        details.append(row)
    report = {}
    for key, job in jobs.items():
        report[key] = {}
        for split in splits:
            subset = [r for r in details if r["split"] == split]
            report[key][split] = summarize(
                job.labels, [r["expected"] for r in subset], [r[key] for r in subset]
            )
    return report, details


def check(folder: Path) -> dict:
    """Check all saved decisions rather than relying on total accuracy alone."""
    report, details = measure(folder)
    if json.loads((folder / "summary.json").read_text(encoding="utf-8")) != report:
        raise ValueError("The region counts have changed.")
    with (folder / "csv/predictions.csv").open(newline="", encoding="utf-8") as file:
        for actual, expected in zip(details, csv.DictReader(file), strict=True):
            for key, value in actual.items():
                if key.endswith("_score"):
                    if abs(float(value) - float(expected[key])) > 0.0001:
                        raise ValueError(f"Changed score for {actual['file']} at {key}")
                elif value != expected[key]:
                    raise ValueError(f"Changed decision for {actual['file']} at {key}")
    return report


def run(output: Path, device: str) -> dict:
    """Build fresh models, then open the two independent evaluation manifests."""
    import torch

    from ..gameplay.train import configure_device, EPOCHS, SEED

    if output.exists():
        raise FileExistsError(output)
    configure_device(device)
    torch.set_num_threads(2)
    reference = json.loads((REFERENCE / "training.json").read_text(encoding="utf-8"))
    if (reference["epochs"], reference["seed"]) != (EPOCHS, SEED):
        raise ValueError("Use the reference seed and epoch count for this comparison.")
    rows = [r for r in load(GAME) if r.split in ("train", "validation")]
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp) / "comparison"
        folder.mkdir()
        results = {"wide": reference["results"]["equipment"]}
        for key, job in regions().items():
            if key != "wide":
                results[key] = fit_region(job, rows, folder / key, device, EPOCHS)
        save(
            folder / "training.json",
            {
                "game": GAME,
                "device": device,
                "hardware": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
                "torch": str(torch.__version__),
                "opencv": cv2.__version__,
                "epochs": EPOCHS,
                "seed": SEED,
                "reference": "wide",
                "results": results,
            },
        )
        report, details = measure(folder)
        save(folder / "summary.json", report)
        (folder / "csv").mkdir()
        with (folder / "csv/predictions.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(details[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(details)
        folder.rename(output)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="Replay the stored comparison")
    action.add_argument("--output", type=Path, help="Train in a fresh directory")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    results = check(REPLAY) if args.check else run(args.output, args.device)
    print(json.dumps(results, indent=2))
