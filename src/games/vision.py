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


def model_name(value):
    """Keep game-specific weights next to their profile."""
    if not isinstance(value, str) or (value and not re.fullmatch(r"[\w-][\w.-]*\.onnx", value)):
        raise ValueError("Choose an ONNX file beside the game profile.")
    return value


def input_dimensions(value):
    """Validate RGB model dimensions before allocating input buffers."""
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or not all(type(v) is int and 32 <= v <= 512 for v in value)):
        raise ValueError("Use integer model dimensions between 32 and 512.")
    return tuple(value)


@dataclass(frozen=True)
class ArcLayout:
    """Clockwise sectors and normalized distances inside one menu capture."""

    color: str
    directions: tuple
    center: tuple
    radius: float
    offset: float
    icon_radius: float

    @classmethod
    def parse(cls, data):
        if set(data) - {"color", "directions", "center", "radius", "offset", "icon_radius"}:
            raise ValueError("Unknown wheel marker setting.")
        color = data.get("color")
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError("Use #RRGGBB for the wheel highlight.")
        rgb = bytes.fromhex(color[1:])
        if max(rgb) < 80 or max(rgb) - min(rgb) < .35 * max(rgb):
            raise ValueError("Use a bright, saturated wheel highlight.")
        names = data.get("directions")
        if not isinstance(names, list) or not 3 <= len(names) <= 16:
            raise ValueError("List 3 to 16 wheel directions in clockwise order.")
        names = tuple(label(n, "direction") for n in names)
        if len(set(n.casefold() for n in names)) != len(names):
            raise ValueError("Use distinct wheel direction names.")
        center = data.get("center", [.5, .5])
        if not isinstance(center, list) or len(center) != 2:
            raise ValueError("Provide the wheel center as [x, y].")
        point = tuple(number(v, 0, 1, "Center") for v in center)
        limit = min(min(point), 1 - max(point))
        radius = number(data.get("radius", .45), .1, limit, "Radius")
        return cls(color, names, point, radius,
                   number(data.get("offset", 0), -360, 360, "Clockwise offset"),
                   number(data.get("icon_radius", .75), .2, .95, "Icon radius"))

    def as_dict(self):
        return {**asdict(self), "directions": list(self.directions), "center": list(self.center)}


def wheel_reader(marker):
    """Only registered readers can be selected by a game profile."""
    if isinstance(marker, ArcLayout):
        from src.detection.wheel_marker import ArcReader

        return ArcReader
    if marker == "red_arc":
        from src.games.red_dead_redemption_2 import WheelReader

        return WheelReader
    if marker == "":
        return None
    raise ValueError("Unsupported wheel marker.")


@dataclass(frozen=True)
class RadialMenu:
    """Keep the menu crop and optional cursor tracking specific to one game."""

    enabled: bool = False
    region: tuple = ()
    reference: str = ""
    open_threshold: float = .48
    model: str = ""
    input_size: tuple = (64, 64)
    model_region: tuple = ()
    marker: str | ArcLayout = ""
    icons: bool = False
    samples: tuple = ()

    @property
    def tracks_marker(self):
        return bool(self.enabled and self.marker)

    @property
    def configured(self):
        return bool(self.enabled or self.region or self.model or self.marker)

    def as_dict(self):
        settings = {"enabled": self.enabled}
        if self.region:
            settings["region"] = list(self.region)
        if self.reference:
            settings["reference"] = self.reference
        if self.model:
            settings.update(model=self.model, input_size=list(self.input_size))
        if self.model_region:
            settings["model_region"] = list(self.model_region)
        if self.marker:
            settings["marker"] = self.marker.as_dict() if isinstance(self.marker, ArcLayout) else self.marker
            settings["icons"] = self.icons
        if self.samples:
            settings["samples"] = [asdict(s) for s in self.samples]
        if self.reference or self.model or not math.isclose(self.open_threshold, .48, rel_tol=1e-15):
            settings["open_threshold"] = self.open_threshold
        return settings

    def override(self, section):
        """Use a centered outline, a reference image or a binary menu model."""
        if not isinstance(section, dict):
            raise ValueError("Invalid radial menu settings.")
        reference = visual_name(section["reference"]) if "reference" in section else self.reference
        region = rectangle(section["region"]) if "region" in section else self.region
        model = model_name(section.get("model", self.model))
        model_region = rectangle(section["model_region"]) if "model_region" in section else self.model_region
        marker = section.get("marker", self.marker)
        if isinstance(marker, dict):
            marker = ArcLayout.parse(marker)
        wheel_reader(marker)
        samples = _choices(section["samples"], samples=True) if "samples" in section else self.samples
        icons = flag(section.get("icons", bool(samples) if "samples" in section else self.icons))
        if samples and not isinstance(marker, ArcLayout):
            raise ValueError("Wheel samples require a color and sector layout.")
        if isinstance(marker, ArcLayout) and icons and not samples:
            raise ValueError("Provide highlighted wheel samples to switch effects.")
        if icons and not marker:
            raise ValueError("Wheel icons require a marker reader.")
        if (model_region or marker == "red_arc") and not model:
            raise ValueError("A model region or marker needs a menu model.")
        if reference and model:
            raise ValueError("Choose either a menu model or a reference image.")
        if reference and not region:
            raise ValueError("A wheel reference needs its game region.")
        threshold = self.open_threshold
        if bool(model) != bool(self.model):
            threshold = .85 if model else .48
        return RadialMenu(
            enabled=flag(section.get("enabled", self.enabled or bool(region or model or marker))),
            region=region, reference=reference, model=model, model_region=model_region, marker=marker,
            icons=icons, samples=samples,
            input_size=input_dimensions(section.get("input_size", self.input_size)),
            open_threshold=number(section.get("open_threshold", threshold),
                                  .5 if model else .1, 1, "Wheel threshold"),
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
        raise ValueError("Expected a list of visual labels.")
    if samples and len(entries) > 32:
        raise ValueError("Use up to 32 reference images.")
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


def hud_extractor(name):
    """Keep exceptional HUD geometry in the owning game module."""
    if name == "requiem":
        from src.games.resident_evil_requiem import equipped_icon

        return equipped_icon
    raise ValueError("Unsupported HUD extractor.")


def shortcut_reader(layout):
    """Resolve a registered game layout without loading code from a profile."""
    if layout == "requiem":
        from src.games import resident_evil_requiem

        return resident_evil_requiem
    raise ValueError("Unsupported shortcut layout.")


@dataclass(frozen=True)
class ShortcutHUD:
    """A transient group of assignable slots and a shared set of icon examples."""

    enabled: bool = False
    layout: str = ""
    region: tuple = ()
    samples: tuple = ()
    confidence: float = .85

    def as_dict(self):
        if not self.layout:
            return {"enabled": False}
        return dict(enabled=self.enabled, layout=self.layout, region=list(self.region),
                    samples=[asdict(s) for s in self.samples], confidence=self.confidence)

    def override(self, section):
        if not isinstance(section, dict):
            raise ValueError("Invalid shortcut HUD settings.")
        enabled = flag(section.get("enabled", self.enabled or bool(section.get("layout"))))
        if not enabled and not self.layout and set(section) <= {"enabled"}:
            return self
        layout = section.get("layout", self.layout)
        shortcut_reader(layout)
        samples = _choices(section["samples"], samples=True) if "samples" in section else self.samples
        if not samples or len({s.name for s in samples}) != len({(s.name, s.preset) for s in samples}):
            raise ValueError("Provide shortcut examples with one preset per item.")
        return ShortcutHUD(enabled, layout, rectangle(section.get("region", self.region)), samples,
                           number(section.get("confidence", self.confidence), .5, 1, "Confidence"))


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
            raise ValueError("Invalid held item view settings.")
        supplied = bool(section.get("model") or section.get("samples"))
        enabled = flag(section.get("enabled", self.enabled or supplied))
        if not enabled and not self.configured and set(section) <= {"enabled"}:
            return self
        samples = _choices(section["samples"], samples=True) if "samples" in section else self.samples
        classes = _choices(section["classes"]) if "classes" in section else self.classes
        model = model_name(section.get("model", self.model))
        if bool(model) != bool(classes):
            raise ValueError("Specify the model and its ordered classes together.")
        if not samples and not model:
            raise ValueError("Add a held item example or a model.")
        size = input_dimensions(section.get("input_size", self.input_size))
        return Equipment(enabled=enabled, region=rectangle(section.get("region", self.region)),
                         samples=samples, model=model, classes=classes, input_size=size,
                         confidence=number(section.get("confidence", self.confidence), .5, 1, "Confidence"))
