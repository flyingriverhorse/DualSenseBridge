"""Reading trigger profiles from profiles.json (shared by bridge.py and app.py)."""

import json
import os
import sys
from pathlib import Path


def profiles_path():
    """Next to the .exe (editable) if present, else the copy bundled inside it, else next to this file."""
    if getattr(sys, "frozen", False):
        beside = os.path.join(os.path.dirname(sys.executable), "profiles.json")
        if os.path.exists(beside):
            return beside
        return os.path.join(sys._MEIPASS, "profiles.json")
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profiles.json"))


def game_folders():
    """Discover game folders, preferring external profiles over packaged defaults."""
    roots = [Path(profiles_path()).parent]
    if getattr(sys, "frozen", False):
        roots = [Path(sys._MEIPASS), Path(sys.executable).parent]
    return {p.parent.name: p for root in roots for p in sorted((root / "profiles").glob("*/profile.json"))}


def read_profiles():
    """Merge shared presets, legacy entries and each game with its optional variants."""
    with open(profiles_path(), encoding="utf-8") as f:
        catalog = json.load(f)
    for key, path in game_folders().items():
        if key.startswith("_") or key == "off":
            continue
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(entry, dict):
                continue
            variants = entry.pop("_variants", {})
            if not isinstance(variants, dict):
                variants = {}
            for name, profile in [(key, entry), *variants.items()]:
                if (name == key or name.startswith(key + "_")) and isinstance(profile, dict):
                    catalog.setdefault(name, profile)  # legacy monolithic overrides still work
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
