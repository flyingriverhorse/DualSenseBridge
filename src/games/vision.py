"""Portable visual settings shared by game folders, the UI and local preferences."""

from dataclasses import dataclass
import math


def label(value, field="name"):
    """Read a non-empty label from a game profile."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Choose a {field}.")
    return value.strip()


def number(value, lower, upper, field):
    """Reject booleans and non-finite numbers before converting coordinates to pixels."""
    if type(value) not in (int, float) or not lower <= value <= upper or not math.isfinite(value):
        raise ValueError(f"{field} must be between {lower} and {upper}.")
    return value


def rectangle(value):
    """Return x, y, width and height in fractions of the game client, never the desktop."""
    if not isinstance(value, (tuple, list)) or len(value) != 4:
        raise ValueError("A capture region needs x, y, width and height.")
    x, y, w, h = (number(v, 0, 1, "Coordinate") for v in value)
    if not (w > 0 and h > 0 and x + w <= 1.000001 and y + h <= 1.000001):
        raise ValueError("Select an area inside the game window.")
    return x, y, w, h


@dataclass(frozen=True)
class Area:
    """A named search location. All HUD locations use the same icon library."""

    name: str
    region: tuple

    def as_dict(self):
        return {"name": self.name, "region": list(self.region)}


def read_areas(entries):
    """Allow one primary region and a few alternative layouts without unbounded capture."""
    if not isinstance(entries, list) or len(entries) > 8:
        raise ValueError("Provide up to eight HUD locations.")
    result = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("A HUD location needs a name and a region.")
        area = Area(label(entry.get("name")), rectangle(entry.get("region")))
        if any(a.name.casefold() == area.name.casefold() or a.region == area.region for a in result):
            raise ValueError("Choose a different name and position for each HUD location.")
        result.append(area)
    return tuple(result)
