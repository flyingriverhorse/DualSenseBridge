"""Regions, label order and OpenCV inference shared by the two game experiments."""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

from src.detection.scene_cnn import SceneModel
from training.first_person.data import read_crop

from .data import Frame


@dataclass(frozen=True)
class Task:
    """One independent visual observation with a final fallback class."""

    name: str
    region: tuple[float, float, float, float]
    size: tuple[int, int]
    labels: tuple[str, ...]
    confidence: float = 0.85
    features: str = "rgb"
    layout_jitter: bool = False

    def crop(self, frame: Frame) -> Image.Image:
        """Apply the exact same coordinate rounding as desktop capture."""
        return read_crop(frame.path, self.region)

    def model(self, folder: Path) -> SceneModel:
        """Load the exported model with the desktop's OpenCV adapter."""
        return SceneModel(
            folder / f"{self.name}.onnx", self.size, len(self.labels) - 1, self.confidence
        )

    def label(self, frame: Frame) -> str:
        """Read only this task's column, regardless of other visible states."""
        return getattr(frame, self.name)

    def predict(self, model: SceneModel, image: Image.Image) -> tuple[str, float]:
        """Report the label and the highest score among the non-fallback classes."""
        index, score = model.predict(image)
        return self.labels[-1 if index is None else index], score


def tasks(game: str, *, layout_jitter: bool = False) -> list[Task]:
    """The game controls the framing. Prompts never select controller presets."""
    if game == "metro_exodus":
        return [
            Task("equipment", (0.045, 0.065, 0.91, 0.79), (96, 64), ("map", "unknown")),
            Task(
                "menu",
                (0.0195, 0.7019, 0.161, 0.2862),
                (48, 48),
                ("open", "closed"),
                layout_jitter=layout_jitter,
            ),
            Task(
                "hud",
                (0.505, 0.65, 0.065, 0.11),
                (48, 48),
                ("book", "bag", "unknown"),
                layout_jitter=layout_jitter,
            ),
        ]
    if game == "red_dead_redemption_2":
        return [
            Task("equipment", (0.005, 0.11, 0.99, 0.745), (96, 64), ("map", "unknown")),
            Task(
                "menu",
                (0.29, 0.155, 0.42, 0.75),
                (64, 64),
                ("open", "closed"),
                layout_jitter=layout_jitter,
            ),
        ]
    raise ValueError(f"No visual tasks for {game}")


def selected(game: str, folder: Path) -> list[Task]:
    """Recover the chosen sizes and thresholds. Verify the ONNX files before loading."""
    report = json.loads((folder / "training.json").read_text(encoding="utf-8"))
    if report["game"] != game:
        raise ValueError(f"Wrong game for {folder}")
    chosen = []
    for base in tasks(game):
        details = report["results"][base.name]
        params = details["task"]
        params.setdefault("layout_jitter", False)
        width, height = params["size"]
        job = replace(
            base,
            size=(width, height),
            features=params["features"],
            confidence=params["confidence"],
            layout_jitter=params["layout_jitter"],
        )
        if json.loads(json.dumps(asdict(job))) != params:
            raise ValueError(f"Region or labels changed for {base.name}")
        raw = (folder / f"{base.name}.onnx").read_bytes()
        if sha256(raw).hexdigest() != details["model_sha256"]:
            raise ValueError(f"Wrong weights for {base.name}")
        chosen.append(job)
    return chosen
