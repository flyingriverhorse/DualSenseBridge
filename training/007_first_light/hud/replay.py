"""Replay the 007 icon classifier on the reviewed HUD inputs."""

from base64 import b64encode
from pathlib import Path
from urllib.parse import urlparse

from src.detection.hud_cnn import CnnModel, MIN_CONFIDENCE

from . import data


def original(record: data.Record) -> Path:
    """Map a reviewed PGM name to the matching local source screenshot."""
    suffix = Path(urlparse(record.url).path).suffix.lower()
    if suffix not in (".jpg", ".jpeg", ".png", ".webp"):
        raise ValueError(f"{record.name} has an unsupported screenshot format.")
    return Path(record.name).with_suffix(suffix)


def replay() -> dict:
    """Return one rendered grid and one classifier decision per reviewed screenshot."""
    hud, _ = data.configuration(data.ROOT)
    model = CnnModel(data.ROOT / "model.onnx", hud["classes"])
    rows = []
    records = data.read_records(data.ROOT)
    for record in records:
        grid = data.read_grid(data.ROOT, record)
        item, score = model.classify(grid)
        frame = original(record)
        if not (data.ROOT / "screenshots" / frame).is_file():
            raise FileNotFoundError(frame)
        rows.append(
            {
                "id": frame.stem,
                "file": frame.name,
                "source": record.page,
                "group": record.group,
                "split": record.split,
                "label": record.label,
                "decision": item["preset"] if item else data.UNKNOWN,
                "score": round(score, 4),
                "level": record.threshold,
                "box": [record.x, record.y, record.width, record.height],
                "grid": b64encode(grid.tobytes()).decode("ascii"),
            }
        )
    return {"minimum": MIN_CONFIDENCE, "items": rows}
