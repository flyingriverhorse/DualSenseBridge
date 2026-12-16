"""Replay the 007 driving model and trigger state on a timed series of still frames."""

from base64 import b64encode
import csv
import json
from pathlib import Path

from PIL import Image

from src.detection.driving import ChaseModel, DrivingState, GRACE_SECONDS
from src.games.feedback import Feedback

ROOT = Path(__file__).resolve().parent
DRIVING_CSV = ROOT / "driving.csv"


def replay(frames: dict[str, Path]) -> dict:
    """Run the shipped model and state machine on an illustrative sequence of stills."""
    folder = ROOT.parents[2] / "profiles/007_first_light"
    settings = Feedback.from_game(json.loads((folder / "profile.json").read_text(encoding="utf-8")))
    model = ChaseModel(folder / settings.drive_model)
    state = DrivingState(enter_score=settings.drive_enter, keep_score=settings.drive_keep)
    steps = []
    for now, key in [
        (0.0, "qd10-069"),
        (0.4, "qd10-068"),
        (0.8, "rk10-020"),
        (1.4, "qd10-069"),
        (2.0, "qd01-006"),
        (2.6, "qd10-080"),
    ]:
        with Image.open(frames[key]) as frame:
            side = min(frame.size)
            x, y = (frame.width - side) // 2, (frame.height - side) // 2
            crop = frame.crop((x, y, x + side, y + side)).convert("RGB")
        score = model.score(crop)
        if not state.due(now, True):
            raise ValueError(f"Replay step at {now} seconds is too early")
        state.observe(score, now)
        steps.append(
            {
                "id": key,
                "time": now,
                "score": round(score, 7),
                "active": state.active,
                "seen": state.last_seen == now,
                "lastSeen": state.last_seen,
                "grid": b64encode(model.grayscale(crop).tobytes()).decode("ascii"),
            }
        )
    with DRIVING_CSV.open(encoding="utf-8", newline="") as stream:
        sections = [
            row
            for row in csv.DictReader(stream)
            if row["split"] == "validation" and row["label"] == "chase"
        ]
    return {
        "enter": state.enter_score,
        "keep": state.keep_score,
        "grace": GRACE_SECONDS,
        "preset": settings.drive_preset,
        "model": settings.drive_model,
        "steps": steps,
        "sections": sections,
    }
