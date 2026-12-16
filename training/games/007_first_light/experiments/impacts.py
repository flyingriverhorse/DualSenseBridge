"""Fit and replay an offline punch contact CNN from annotated gameplay videos."""

import argparse
from collections import deque
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path

import cv2
import numpy as np

from training.cli_paths import workspace_path

STEP_MS = 50
CONTACT_MS = 100
WIDTH, HEIGHT = 160, 90


@dataclass
class Clip:
    name: str
    contacts: list[int]
    times: list[int]
    windows: np.ndarray


def read_clip(path: Path, contacts: list[int]) -> Clip:
    """Keep the current view and two earlier views, resetting history for every file."""
    video = cv2.VideoCapture(str(path))
    times, windows = [], []
    history: deque[np.ndarray] = deque(maxlen=3)
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps < 1000 / STEP_MS:
            raise ValueError(f"{path}: expected a readable constant-rate video at 20 fps or more")
        index = next_ms = 0
        while True:
            ok, frame = video.read()
            if not ok:
                break
            now = round(index * 1000 / fps)
            index += 1
            if now < next_ms:
                continue
            next_ms += STEP_MS
            small = cv2.resize(frame, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
            history.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
            if len(history) == 3:
                times.append(now)
                windows.append(np.stack(list(history)))
    finally:
        video.release()
    if not times or any(t < times[0] or t > times[-1] for t in contacts):
        raise ValueError(f"{path}: need a complete window at each contact")
    if contacts != sorted(set(contacts)):
        raise ValueError(f"{path}: list each contact once in chronological order")
    return Clip(path.name, contacts, times, np.stack(windows))


def load(manifest: Path) -> dict[str, list[Clip]]:
    """Keep recording sessions and identical video files out of the other split."""
    splits: dict[str, list[Clip]] = {"train": [], "test": []}
    sessions: dict[str, str] = {}
    seen = set()
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            path = (manifest.parent / row["file"]).resolve()
            if path.parent != manifest.parent.resolve() or not path.is_file():
                raise ValueError(f"{path}: place each video beside the manifest")
            split, session = row["split"], row["session"].strip()
            if split not in splits or not session or sessions.setdefault(session, split) != split:
                raise ValueError(f"{path}: assign each session to train or test exclusively")
            digest = sha256()
            with path.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.digest() in seen:
                raise ValueError(f"{path}: duplicate video")
            seen.add(digest.digest())
            contacts = [int(value) for value in row["contacts_ms"].split()]
            splits[split].append(read_clip(path, contacts))
    if not all(any(clip.contacts for clip in clips) for clips in splits.values()):
        raise ValueError("Include annotated contacts in both train and test sessions")
    return splits


def events(clip: Clip, scores: list[float]) -> dict:
    """Count one pulse per rising edge and match each contact at most once."""
    armed = True
    missed = clip.contacts.copy()
    false_alarms, delays = [], []
    for now, score in zip(clip.times, scores, strict=True):
        if score < 0.4:
            armed = True
        if not armed or score < 0.8:
            continue
        armed = False
        match = next((t for t in missed if 0 <= now - t < CONTACT_MS), None)
        if match is None:
            false_alarms.append(now)
        else:
            missed.remove(match)
            delays.append(now - match)
    return {
        "file": clip.name,
        "delay_ms": delays,
        "missed_ms": missed,
        "false_pulses_ms": false_alarms,
    }


def train(manifest: Path, destination: Path, epochs: int) -> list[dict]:
    """Train on fixed windows, then replay held-out recordings through OpenCV."""
    import onnx
    import torch
    from training.experiments.first_person.train import network
    from training.onnx_graph import classifier_graph

    if epochs < 1:
        raise ValueError("Choose at least one epoch")
    if destination.exists():
        raise FileExistsError(f"Choose a fresh run directory: {destination}")
    splits = load(manifest)
    clips = splits["train"]
    pixels = torch.from_numpy(np.concatenate([clip.windows for clip in clips]))
    labels = torch.tensor(
        [
            int(any(0 <= now - t < CONTACT_MS for t in clip.contacts))
            for clip in clips
            for now in clip.times
        ]
    )
    counts = torch.bincount(labels, minlength=2)
    if counts.min().item() == 0:
        raise ValueError("Training needs both contact and non-contact windows")
    torch.manual_seed(704)
    model = network(2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    weights = 1.0 / counts.float()[labels]
    for _ in range(epochs):
        indices = torch.multinomial(weights, len(labels), replacement=True)
        for batch in indices.split(32):
            optimizer.zero_grad(set_to_none=True)
            logits = model(pixels[batch].float() / 255)
            loss = torch.nn.functional.cross_entropy(logits, labels[batch])
            loss.backward()
            optimizer.step()

    destination.mkdir(parents=True)
    path = destination / "impacts.onnx"
    graph = classifier_graph(
        model.eval(), 2, (3, HEIGHT, WIDTH), title="Contact", input_name="views"
    )
    onnx.save(graph, path)
    detector = cv2.dnn.readNetFromONNX(str(path))
    report = []
    for clip in splits["test"]:
        scores = []
        for window in clip.windows:
            x = window[None].astype(np.float32) / 255
            detector.setInput(x)
            logits = detector.forward()
            with torch.no_grad():
                expected = model(torch.from_numpy(x)).numpy()
            np.testing.assert_allclose(logits, expected, rtol=0.0, atol=1e-4)
            scores.append(float(torch.from_numpy(logits).softmax(1)[0, 1]))
        report.append(events(clip, scores))
    (destination / "replay.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("destination")
    parser.add_argument("--epochs", type=int, default=20)
    args = parser.parse_args()
    try:
        labels_path = workspace_path(parser, args.manifest)
        run_path = workspace_path(parser, args.destination)
        print(json.dumps(train(labels_path, run_path, args.epochs), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
