"""Train an RDR2 menu model while keeping the original held-map classifier fixed."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import cv2
from PIL import Image
import torch

from ..gameplay.data import Frame, WHEEL_GAME
from ..gameplay.replay import create_profile
from ..gameplay.selection import variants
from ..gameplay.tasks import Task, selected
from ..gameplay.train import configure_device, fit, EPOCHS, SEED
from .wheels import development, partial_predictions, REVISED, save_table


def partial_cost(job: Task, folder: Path, validation: list[Frame]) -> float:
    """Balance missed wheels and false opens across partial validation images."""
    if not validation or any(f.split != "validation" for f in validation):
        raise ValueError("Selection requires validation images only.")
    model = job.model(folder)
    errors: dict[str, list[bool]] = {"open": [], "closed": []}
    for frame in validation:
        with Image.open(frame.path) as source:
            results = partial_predictions(job, model, source)
        errors[frame.menu].extend(label != frame.menu for label in results.values())
    misses, false_opens = errors["open"], errors["closed"]
    return (sum(misses) / len(misses) + 2 * sum(false_opens) / len(false_opens)) / 3


def train(rows: list[Frame], output: Path, device: str, *, epochs: int = EPOCHS) -> dict:
    """Compare input variants using four partial views and the original validation score."""
    if output.exists():
        raise FileExistsError(output)
    configure_device(device)
    data = [f for f in rows if f.split in ("train", "validation")]
    validation = [f for f in data if f.split == "validation"]
    baseline = json.loads((REVISED / "training.json").read_text(encoding="utf-8"))
    menu = selected(WHEEL_GAME, REVISED)[1]
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        run = Path(temp) / "models"
        run.mkdir()
        scores = []
        best = None
        for job in variants(menu):
            for partial in (False, True):
                with TemporaryDirectory(dir=temp) as trial:
                    here = Path(trial)
                    result = fit(
                        job, data, here, device, epochs, fixed_threshold=True, partial=partial
                    )
                    result.pop("scores")
                    extra = partial_cost(job, here, validation)
                    score = (result["cost"] + extra) / 2
                    details = {
                        "features": job.features,
                        "partial": partial,
                        "epoch": result["selected_epoch"],
                        "validation_cost": result["cost"],
                        "partial_cost": extra,
                        "combined_cost": score,
                    }
                    scores.append(details)
                    print(details, flush=True)
                    if best is None or score < best["combined_cost"]:
                        best = {**result, "partial": partial, "combined_cost": score}
                        for name in ("menu.onnx", "csv/menu.csv"):
                            (run / name).parent.mkdir(exist_ok=True)
                            copyfile(here / name, run / name)
        if best is None:
            raise ValueError("No validation scores.")
        copyfile(REVISED / "equipment.onnx", run / "equipment.onnx")
        save_table(run / "csv/selection.csv", scores)
        meta = {
            "game": WHEEL_GAME,
            "seed": SEED,
            "epochs": epochs,
            "device": device,
            "hardware": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
            "torch": str(torch.__version__),
            "opencv": cv2.__version__,
            "reused": ["equipment"],
            "results": {"equipment": baseline["results"]["equipment"], "menu": best},
        }
        profile = run / "training.json"
        profile.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
        config = create_profile(WHEEL_GAME, selected(WHEEL_GAME, run))
        (run / "profile.json").write_text(
            json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        run.rename(output)
    return best


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--output", type=Path, required=True, help="New folder for the study")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(2)
    result = train(development(), args.output / "models", args.device)
    print("Selected", result["task"]["features"], "partial framing", result["partial"])
