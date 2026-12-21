"""Per-game feedback choices, independent of screen capture and controller hardware."""

from dataclasses import dataclass

from src.controller.mapping import XBOX
from src.games.vision import Equipment, RadialMenu, ShortcutHUD, model_name, number, read_areas

# The two extra bits exist only in the match mask. The gamepad report is never changed.
LT, RT = 1 << 16, 1 << 17
BUTTONS = {**XBOX, "LT": LT, "RT": RT}
DEFAULT_BINDING = ("X", "melee_hits", "melee_swing")


def button_mask(name):
    """Match one mapped Xbox button or a two-button combination in either order."""
    parts = name.split("+")
    if len(parts) not in (1, 2) or len(set(parts)) != len(parts) or any(p not in BUTTONS for p in parts):
        raise ValueError(f"Invalid button combination: {name}")
    return sum(BUTTONS[p] for p in parts)


def _preset(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Choose a preset name.")
    return name


def _bindings(values):
    """Pair each press with its optional hold effect, rejecting orphan and duplicate rules."""
    if not isinstance(values, dict):
        raise ValueError("Expected button bindings.")
    result = []
    masks = set()
    for name, effect in values.items():
        if name.endswith("_hold"):
            if name[:-5] not in values:
                raise ValueError(f"Missing press preset for {name}.")
            continue
        mask = button_mask(name)
        if mask in masks:
            raise ValueError(f"Duplicate button combination: {name}")
        masks.add(mask)
        result.append((name, _preset(effect), _preset(values.get(name + "_hold", effect))))
    return tuple(result)


def _flag(section, key, default):
    value = section.get(key, default)
    if not isinstance(value, bool):
        raise ValueError(f"Expected true or false for {key}.")
    return value


@dataclass(frozen=True)
class Action:
    """Precomputed controller rule for the engine's input loop."""

    mask: int
    effects: tuple
    block_lt: bool = False
    keep: bool = False
    labels: tuple = ("", "")


@dataclass(frozen=True)
class Feedback:
    """Independent sources. A personal switch still gates the whole profile."""

    controller: bool = False
    bindings: tuple = ()
    keep_after_release: tuple = ()
    block_lt: bool = False
    driving: bool = False
    drive_preset: str = "racing"
    drive_requires_pedal: bool = False
    drive_model: str = ""
    drive_enter: float = .90
    drive_keep: float = .60
    hud: bool = True
    hud_regions: tuple = ()
    radial: RadialMenu = RadialMenu()
    equipment: Equipment = Equipment()
    shortcuts: ShortcutHUD = ShortcutHUD()

    @classmethod
    def from_game(cls, profile):
        """Read current settings and keep older HUD profiles working without a migration."""
        hud = profile.get("hud") or {}
        melee = hud.get("melee")
        driving = hud.get("driving")
        if melee and (not isinstance(melee, list) or len(melee) != 2):
            raise ValueError("Expected two legacy melee presets.")
        legacy = cls(
            controller=bool(melee),
            bindings=(("X", _preset(melee[0]), _preset(melee[1])),) if melee else (),
            block_lt=bool(melee),
            driving=bool(driving),
            drive_requires_pedal=bool(driving),  # legacy HUD profiles used a pedal gate
            drive_preset=_preset(driving) if driving else "racing",
            hud_regions=read_areas(hud.get("regions", [])),
        )
        return legacy.override(profile.get("detection", {}))

    def override(self, detection):
        """Merge only explicitly supplied options, preserving the game's other defaults."""
        if not isinstance(detection, dict):
            raise ValueError("Invalid detection settings.")
        controller = detection.get("controller", {})
        driving = detection.get("driving", {})
        icons = detection.get("hud", {})
        if not all(isinstance(s, dict) for s in (controller, driving, icons)):
            raise ValueError("Expected controller, driving and HUD settings.")
        enabled = _flag(controller, "enabled", self.controller)
        rules = _bindings(controller["bindings"]) if "bindings" in controller else self.bindings
        if enabled and not rules:
            raise ValueError("Assign a button before enabling controller input.")
        buttons = {name for name, _, _ in rules}
        keep = controller.get("keep_after_release", [b for b in self.keep_after_release if b in buttons])
        if (not isinstance(keep, list) or not all(isinstance(b, str) and b in buttons for b in keep)
                or len(set(keep)) != len(keep)):
            raise ValueError("Keep after release needs a list of distinct assigned buttons.")
        enter = number(driving.get("enter_threshold", self.drive_enter), .5, 1, "Driving entry threshold")
        sustain = number(driving.get("keep_threshold", self.drive_keep), .5, enter, "Driving hold threshold")
        return Feedback(
            controller=enabled,
            bindings=rules,
            keep_after_release=tuple(keep),
            block_lt=_flag(controller, "block_lt", self.block_lt),
            driving=_flag(driving, "enabled", self.driving),
            drive_preset=_preset(driving.get("preset", self.drive_preset)),
            drive_requires_pedal=_flag(driving, "require_pedal", self.drive_requires_pedal),
            drive_model=model_name(driving.get("model", self.drive_model)),
            drive_enter=enter,
            drive_keep=sustain,
            hud=_flag(icons, "enabled", self.hud),
            hud_regions=read_areas(icons["regions"]) if "regions" in icons else self.hud_regions,
            radial=self.radial.override(detection["radial"]) if "radial" in detection else self.radial,
            shortcuts=(self.shortcuts.override(detection["shortcuts"])
                       if "shortcuts" in detection else self.shortcuts),
            equipment=(self.equipment.override(detection["equipment"])
                       if "equipment" in detection else self.equipment),
        )

    def as_dict(self):
        """Write the same detection format for local settings and shared game folders."""
        values = {}
        for button, press, hold in self.bindings:
            values[button] = press
            if hold != press:
                values[button + "_hold"] = hold
        return {
            "controller": {"enabled": self.controller, "bindings": values, "block_lt": self.block_lt,
                           "keep_after_release": list(self.keep_after_release)},
            "driving": {"enabled": self.driving, "preset": self.drive_preset,
                        "require_pedal": self.drive_requires_pedal, "model": self.drive_model,
                        "enter_threshold": self.drive_enter, "keep_threshold": self.drive_keep},
            "hud": {"enabled": self.hud, "regions": [a.as_dict() for a in self.hud_regions]},
            "radial": self.radial.as_dict(),
            "shortcuts": self.shortcuts.as_dict(),
            "equipment": self.equipment.as_dict(),
        }

    @property
    def visuals(self):
        """Names of visual crops retained by the current settings, including disabled sources."""
        names = {s.image for s in self.equipment.samples}
        names.update(s.image for s in self.radial.samples)
        names.update(s.image for s in self.shortcuts.samples)
        if self.radial.reference:
            names.add(self.radial.reference)
        return names

    def validate_presets(self, presets):
        """Report unknown effects before starting the capture thread or input rules."""
        names = [self.drive_preset] if self.driving else []
        if self.equipment.enabled:
            names.extend(c.preset for c in self.equipment.classes + self.equipment.samples)
        if self.radial.enabled and self.radial.icons:
            names.extend(s.preset for s in self.radial.samples)
        if self.shortcuts.enabled:
            names.extend(s.preset for s in self.shortcuts.samples)
        if self.controller:
            names.extend(p for _, press, hold in self.bindings for p in (press, hold))
        for name in names:
            if name not in presets:
                raise ValueError(f"Unknown preset: {name}")

    def actions(self, effects):
        """Prefer a combination over a single button. Preserve profile order for ties."""
        if not self.controller:
            return ()
        rules = (Action(button_mask(name), (effects[press], effects[hold]), self.block_lt,
                        keep=name in self.keep_after_release,
                        labels=(f"{name} → {press}", f"{name} (hold) → {hold}"))
                 for name, press, hold in self.bindings)
        return tuple(sorted(rules, key=lambda rule: rule.mask.bit_count(), reverse=True))
