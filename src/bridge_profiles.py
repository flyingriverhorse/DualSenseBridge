"""Reading trigger profiles from profiles.json (shared by bridge.py and app.py)."""

import json
import os
import sys
from pathlib import Path

GAME = "007_first_light"


def profiles_path():
    """Next to the .exe (editable) if present, else the copy bundled inside it, else next to this file."""
    if getattr(sys, "frozen", False):
        beside = os.path.join(os.path.dirname(sys.executable), "profiles.json")
        if os.path.exists(beside):
            return beside
        return os.path.join(sys._MEIPASS, "profiles.json")
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profiles.json"))


def game_folders():
    """Prefer a local 007 profile, ignoring retired game folders left by upgrades."""
    roots = [Path(profiles_path()).parent]
    if getattr(sys, "frozen", False):
        roots = [Path(sys._MEIPASS), Path(sys.executable).parent]
    for root in reversed(roots):
        path = root / "profiles" / GAME / "profile.json"
        if path.is_file():
            return {GAME: path}
    return {}


def read_profiles():
    with open(profiles_path(), encoding="utf-8") as f:
        shared = json.load(f)
    # Older portable installations may still contain the multi-game catalog.
    catalog = {k: shared[k] for k in ("_help", "_presets", "off") if k in shared}
    for key, path in game_folders().items():
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(entry, dict):
                catalog[key] = entry
        except (OSError, ValueError, AttributeError):
            continue
    return catalog


def resolve_profile(profiles, name):
    """Game entry + its preset → {"L2": {...}, "R2": {...}}."""
    entry = profiles[name]
    presets = profiles.get("_presets", {})
    base = presets.get(entry.get("preset"), {}) if entry.get("preset") else {}
    if entry.get("preset") and not base:
        sys.exit(f"Profile '{name}' uses unknown preset '{entry['preset']}'")
    return {"L2": entry.get("L2", base.get("L2")), "R2": entry.get("R2", base.get("R2"))}
