"""Portable visual settings shared by game folders, the UI and local preferences."""

from dataclasses import asdict, dataclass
import math
import re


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


def visual_name(value):
    """Only allow PNG crops under this game's visuals directory."""
    if not isinstance(value, str) or not re.fullmatch(r"visuals/[\w-][\w.-]*\.png", value):
        raise ValueError("Choose a PNG inside visuals/.")
    return value


def flag(value):
    if not isinstance(value, bool):
        raise ValueError("Expected a true or false setting.")
    return value


@dataclass(frozen=True)
class RadialMenu:
    """A cropped open wheel, its highlight color and clockwise slot presets."""

    enabled: bool = False
    region: tuple = ()
    reference: str = ""
    highlight: str = "#ffb532"
    slots: tuple = ()
    first_angle: float = 0
    inner_radius: float = .46
    outer_radius: float = .96
    tolerance: int = 36
    min_fill: float = .045
    open_threshold: float = .48
    require_match: bool = False

    @property
    def configured(self):
        return bool(self.reference and self.slots and self.region)

    def as_dict(self):
        if not self.configured:
            return {"enabled": False}
        return dict(asdict(self), region=list(self.region), slots=list(self.slots))

    def override(self, section):
        """Allow local changes to a supplied wheel without copying the shared reference."""
        if not isinstance(section, dict):
            raise ValueError("Invalid radial menu settings.")
        values = {**asdict(self), **section}
        enabled = flag(values["enabled"])
        if not enabled and not self.configured and set(section) <= {"enabled"}:
            return self
        slots = values["slots"]
        if not isinstance(slots, (list, tuple)) or not 2 <= len(slots) <= 24 or not any(slots):
            raise ValueError("Use 2 to 24 menu slots and assign at least one preset.")
        slots = tuple(label(value, "slot preset") if value is not None else None for value in slots)
        color = values["highlight"]
        if not isinstance(color, str) or not re.fullmatch("#[0-9a-fA-F]{6}", color):
            raise ValueError("Use a highlight color like #ffb532.")
        inner = number(values["inner_radius"], .05, .94, "Inner radius")
        outer = number(values["outer_radius"], inner + .04, 1, "Outer radius")
        return RadialMenu(
            enabled=enabled, region=rectangle(values["region"]), reference=visual_name(values["reference"]),
            highlight=color.lower(), slots=slots, first_angle=number(values["first_angle"], -360, 360, "Angle"),
            inner_radius=inner, outer_radius=outer, tolerance=int(number(values["tolerance"], 1, 120, "Tolerance")),
            min_fill=number(values["min_fill"], .005, 1, "Minimum highlight area"),
            open_threshold=number(values["open_threshold"], .1, 1, "Wheel threshold"),
            require_match=flag(values["require_match"]),
        )


@dataclass(frozen=True)
class Choice:
    """The visible game state and the controller preset associated with it."""

    name: str
    preset: str

    def item(self):
        return {"name": self.name, "preset": self.preset}


@dataclass(frozen=True)
class Example(Choice):
    """A local crop used to match a first-person view across frames."""

    image: str


def _choices(entries, *, samples=False):
    if not isinstance(entries, list):
        raise ValueError("Expected a list of first-person labels.")
    if samples and len(entries) > 32:
        raise ValueError("Use up to 32 reference images or train a first-person model.")
    choices = []
    for row in entries:
        if not isinstance(row, dict):
            raise ValueError("Provide a name and a preset for each game state.")
        name, preset = label(row.get("name")), label(row.get("preset"), "preset")
        if samples:
            choices.append(Example(name, preset, visual_name(row.get("image"))))
        else:
            if any(other.name.casefold() == name.casefold() for other in choices):
                raise ValueError("Choose a different name for each model class.")
            choices.append(Choice(name, preset))
    return tuple(choices)


@dataclass(frozen=True)
class Equipment:
    """First-person recognition from learned views or a game-specific RGB model."""

    enabled: bool = False
    region: tuple = ()
    samples: tuple = ()
    model: str = ""
    classes: tuple = ()
    input_size: tuple = (160, 128)
    confidence: float = .85

    @property
    def configured(self):
        return bool(self.region and (self.samples or self.model))

    def as_dict(self):
        if not self.configured:
            return {"enabled": False}
        return dict(enabled=self.enabled, region=list(self.region),
                    samples=[asdict(s) for s in self.samples], model=self.model,
                    classes=[asdict(c) for c in self.classes], input_size=list(self.input_size),
                    confidence=self.confidence)

    def override(self, section):
        """A personal override may disable recognition and retain all examples and model metadata."""
        if not isinstance(section, dict):
            raise ValueError("Invalid first-person settings.")
        enabled = flag(section.get("enabled", self.enabled))
        if not enabled and not self.configured and set(section) <= {"enabled"}:
            return self
        samples = _choices(section["samples"], samples=True) if "samples" in section else self.samples
        classes = _choices(section["classes"]) if "classes" in section else self.classes
        model = section.get("model", self.model)
        if not isinstance(model, str) or (model and not re.fullmatch(r"[\w-][\w.-]*\.onnx", model)):
            raise ValueError("Choose an ONNX file beside the game profile.")
        if bool(model) != bool(classes):
            raise ValueError("Specify the model and its ordered classes together.")
        if not samples and not model:
            raise ValueError("Add a first-person example or a model.")
        size = section.get("input_size", self.input_size)
        if (not isinstance(size, (list, tuple)) or len(size) != 2
                or not all(type(v) is int and 32 <= v <= 512 for v in size)):
            raise ValueError("Use integer model dimensions between 32 and 512.")
        return Equipment(enabled=enabled, region=rectangle(section.get("region", self.region)),
                         samples=samples, model=model, classes=classes, input_size=tuple(size),
                         confidence=number(section.get("confidence", self.confidence), .5, 1, "Confidence"))
