"""Preview wheel readings from a profile folder and full-window images, offline."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
from PIL import Image

from src.detection.dynamic import Pack
from src.detection.radial import RadialDetector
from src.games.bridge_profiles import read_profiles


def check(folder: Path, captures: list[Path]) -> None:
    profile = folder / "profile.json"
    data = json.loads(profile.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON game profile object.")
    exes = data.get("_exe")
    if not isinstance(exes, list) or not exes or not isinstance(exes[0], str):
        raise ValueError("Provide the game process in _exe.")
    with TemporaryDirectory() as local:
        pack = Pack(Path(local), exes[0], profile)
        pack.feedback.validate_presets(read_profiles()["_presets"])
        wheel = pack.feedback.radial
        if not wheel.enabled:
            raise ValueError("Enable detection.radial in the game profile.")
        detector = RadialDetector.from_pack(pack)
        if detector.reader and detector.reader.warning:
            raise ValueError(detector.reader.warning)
        failed = []
        print("Image | Menu | Direction | Preset")
        for sample in wheel.samples if wheel.icons else ():
            result = detector.inspect_window(pack.visual(sample.image))
            show(sample.image, result)
            if result.preset != sample.preset:
                failed.append(sample.image)
        for path in captures:
            with Image.open(path) as image:
                show(path.name, detector.inspect_window(image))
        if failed:
            raise ValueError("Check visibility, highlight and icon contrast in " + ", ".join(failed))
        if not captures:
            print("Add independent gameplay images after the folder path to test new frames.")


def show(name, result):
    state = "open" if result.visible else "closed"
    print(f"{name} | {state} | {result.highlight or '-'} | {result.preset or '-'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Game folder containing profile.json")
    parser.add_argument("captures", nargs="*", type=Path, help="Optional full game screenshots")
    args = parser.parse_args()
    try:
        check(args.folder, args.captures)
    except (OSError, ValueError, cv2.error) as error:
        parser.exit(1, f"Could not check the wheel. {error}\n")
