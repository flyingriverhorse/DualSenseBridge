"""Game-specific HUD templates and stable, temporary trigger selection."""

import json
import os
import re
import time
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
from PIL import Image

from src.games.feedback import Feedback
from src.games.first_light_007 import legacy_mask
from src.games.vision import Area, flag, hud_extractor, model_name, number, rectangle, visual_name
from src.detection.hud_cnn import CnnModel, candidate
from src.detection.hud_model import HudModel
from src.detection.stability import StableMatch


def bounds(client, region):
    """Normalized x, y, width, height to desktop pixels for this game window."""
    left, top, w, h = client
    x, y, rw, rh = rectangle(region)
    dx, dy = round(w * x), round(h * y)
    # Independent rounding of left + width can overflow by one pixel on odd-sized clients.
    width, height = min(round(w * rw), w - dx), min(round(h * rh), h - dy)
    if min(width, height) < 8:
        raise ValueError("Select an icon at least 8 pixels across.")
    return left + dx, top + dy, width, height


def signature(image):
    # A fixed box allows different client sizes. Ignore HUD tint and overall brightness.
    gray = cv2.resize(np.asarray(image.convert("L")), (80, 48), interpolation=cv2.INTER_AREA)
    if gray.std() < 5:
        raise ValueError("Too little contrast. Select the visible icon more closely.")
    return gray


class Pack:
    """An editable per-executable pack, optionally seeded by the game's shipped folder."""

    def __init__(self, root, exe, source=None):
        exe = exe.strip().lower()
        if (not re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]+\.exe', exe)
                or exe.startswith(".") or (os.path.isreserved(exe) if hasattr(os.path, "isreserved")
                                            else Path(exe).is_reserved())):
            raise ValueError("Choose a game .exe file.")
        self.exe = exe
        self.folder = Path(root) / exe
        self.path = self.folder / "profile.json"
        path = self.path if self.path.is_file() else source
        self.origin = path.parent if path else self.folder
        self.shared = source.parent if source else None
        self.pending_visuals = {}
        data = json.loads(path.read_text(encoding="utf-8")) if path else {}
        if not isinstance(data, dict):
            raise ValueError("Invalid game profile.")
        defaults = json.loads(source.read_text(encoding="utf-8")) if source and path != source else data
        if not isinstance(defaults, dict):
            raise ValueError("Invalid built-in profile.")
        self.choices = defaults.get("choices", {})
        self.hud = defaults.get("hud")
        self.model_path = source.with_name("model.onnx") if source else None
        if not isinstance(self.choices, dict):
            raise ValueError("Invalid preset suggestions.")
        if self.hud is not None:
            if (not isinstance(self.hud, dict) or not (self.hud.get("region") or self.hud.get("regions"))
                    or not (self.hud.get("classes") or self.hud.get("shapes"))):
                raise ValueError("Incomplete HUD settings.")
            classifier = self.hud.get("classifier", "kernel_ridge")
            if classifier not in ("kernel_ridge", "cnn"):
                raise ValueError("Unsupported HUD classifier.")
            if "extractor" in self.hud:
                hud_extractor(self.hud["extractor"])
            flag(self.hud.get("keep_last", False))
            number(self.hud.get("confidence", .8), .8, 1, "HUD confidence")
            classes = self.hud.get("classes")
            if classifier == "cnn" and not classes:
                raise ValueError("CNN requires ordered HUD classes.")
            if classes is not None:
                if (not isinstance(classes, list) or len(classes) < 2
                        or not all(isinstance(item, dict) and isinstance(item.get("name"), str)
                                   and isinstance(item.get("preset"), str) for item in classes)
                        or len({item["name"] if classifier == "cnn" else item["preset"]
                                for item in classes}) != len(classes)):
                    raise ValueError("Invalid HUD classes.")
            if not isinstance(self.hud.get("shapes", []), list):
                raise ValueError("Invalid HUD shapes.")
            for shape in self.hud.get("shapes", []):
                if (not isinstance(shape, dict) or not isinstance(shape.get("name"), str)
                        or not isinstance(shape.get("preset"), str)
                        or not isinstance(shape.get("aspect"), (float, int)) or not shape["aspect"] > 0
                        or not re.fullmatch("[0-9]{24}", str(shape.get("density", "")))):
                    raise ValueError("Invalid HUD shape.")
        detection = data.get("detection", {})
        if not isinstance(detection, dict):
            raise ValueError("Invalid detection settings.")
        self.defaults = Feedback.from_game(defaults) if source else Feedback()
        self.feedback = self.defaults.override(detection) if path == self.path else self.defaults
        if self.hud and not self.hud.get("region"):
            if not self.defaults.hud_regions:
                raise ValueError("Provide at least one HUD area for this model.")
            self.hud = dict(self.hud, region=list(self.defaults.hud_regions[0].region))
        locations = self.feedback.hud_regions
        self.region = (detection.get("region") or (self.hud and self.hud["region"])
                       or (list(locations[0].region) if locations else None))
        if self.hud and self.region != self.hud["region"]:
            # Older personal templates were learned from the full hand-drawn crop.
            self.hud = None
            if "regions" not in detection.get("hud", {}):
                self.feedback = replace(self.feedback, hud_regions=())
        if self.region is not None:
            bounds((0, 0, 10000, 10000), self.region)
        self.items = data.get("items", [])
        if not isinstance(self.items, list) or not all(
                isinstance(i, dict) and all(isinstance(i.get(k), str) for k in ("name", "preset", "icon"))
                for i in self.items):
            raise ValueError("Invalid item list.")
        if self.items and not self.region:
            raise ValueError("Missing HUD region.")
        self.enabled = path == self.path and detection.get("enabled") is True and self.can_switch
        self.local_icons = {i["icon"] for i in self.items} if path == self.path else set()
        self.local_visuals = self.feedback.visuals - self.defaults.visuals

    @property
    def hud_areas(self):
        """Resolve the legacy single rectangle and the configurable list in one place."""
        if self.feedback.hud_regions:
            return self.feedback.hud_regions
        return (Area("HUD", tuple(self.region)),) if self.region else ()

    @property
    def uses_icons(self):
        """Only run HUD inference if an icon source is configured and selected."""
        return bool(self.feedback.hud and self.hud_areas and (self.hud or self.items))

    @property
    def needs_capture(self):
        """Check for visual sources that can run independently."""
        return (self.uses_icons or self.feedback.driving or self.feedback.equipment.enabled
                or self.feedback.radial.tracks_marker or self.feedback.shortcuts.enabled)

    @property
    def can_switch(self):
        return self.feedback.controller or self.needs_capture

    @property
    def marker_only(self):
        """A position is useful for previewing a menu but cannot select a trigger effect."""
        return (self.feedback.radial.tracks_marker and not self.feedback.radial.icons and not self.uses_icons
                and not (self.feedback.controller or self.feedback.driving or self.feedback.equipment.enabled
                         or self.feedback.shortcuts.enabled))

    def item_presets(self):
        """Offer the game’s existing effect labels for optional personal HUD corrections."""
        choices = self.choices.copy()
        view = self.feedback.equipment
        for item in (self.hud or {}).get("classes") or ():
            choices[item["name"]] = item["preset"]
        for label in view.classes:
            choices[label.name] = label.preset
        for item in self.items:
            choices[item["name"]] = item["preset"]
        for sample in view.samples + self.feedback.radial.samples + self.feedback.shortcuts.samples:
            choices[sample.name] = sample.preset
        return choices

    def add_visual(self, image):
        """Stage a user-selected crop in memory. Only save() writes referenced images."""
        name = f"visuals/{uuid4().hex}.png"
        self.pending_visuals[name] = image.convert("RGB")
        return name

    def visual_model(self, name, shared_name):
        """Resolve a profile's visual model without searching other game folders."""
        model_name(name)
        folder = self.shared if self.shared and name == shared_name else self.folder
        path = (folder / name).resolve()
        if path.parent != folder.resolve() or not path.is_file():
            raise ValueError("Invalid local model path.")
        return path

    def visual(self, name):
        """Load a learned example, honoring the shared game folder for built-in assets."""
        visual_name(name)
        if name in self.pending_visuals:
            return self.pending_visuals[name].copy()
        folder = self.shared if self.shared and name in self.defaults.visuals else self.folder
        path = (folder / name).resolve()
        if folder.resolve() not in path.parents:
            raise ValueError("Visual outside game folder.")
        with Image.open(path) as image:
            return image.convert("RGB")

    def image(self, item):
        name = item["icon"]
        if not re.fullmatch(r"icons/[\w.-]+\.png", name):
            raise ValueError("Expected an icon inside icons/.")
        path = (self.origin / name).resolve()
        if self.origin.resolve() not in path.parents:
            raise ValueError("Icon outside game folder.")
        with Image.open(path) as image:
            return image.convert("RGB")

    def _localize(self):
        if self.origin != self.folder:
            for item in self.items:
                self._write_icon(item, self.image(item))
            self.origin = self.folder

    def _write_icon(self, item, image):
        (self.folder / "icons").mkdir(exist_ok=True, parents=True)
        item["icon"] = f"icons/{uuid4().hex}.png"
        image.save(self.folder / item["icon"])

    def learn(self, name, preset, image):
        name = name.strip()
        if not name or not self.region:
            raise ValueError("Select an icon and enter an item name.")
        signature(image)
        self._localize()
        entry = {"name": name, "preset": preset}
        self._write_icon(entry, image)
        for index, old in enumerate(self.items):
            if old["name"].casefold() == name.casefold():
                self.items[index] = entry
                break
        else:
            self.items.append(entry)

    def save(self):
        self._localize()
        self.folder.mkdir(exist_ok=True, parents=True)
        visuals = self.feedback.visuals - self.defaults.visuals
        for name in visuals & self.pending_visuals.keys():
            path = self.folder / visual_name(name)
            if self.folder.resolve() not in path.resolve().parents:
                raise ValueError("Visual outside game folder.")
            path.parent.mkdir(exist_ok=True)
            self.pending_visuals[name].save(path)
        data = {"_exe": [self.exe], "detection": {"region": self.region, "enabled": self.enabled},
                "items": self.items}
        if self.feedback != self.defaults:
            options = self.feedback.as_dict()
            # A local switch must not pin the player to an old model, label order or crop.
            defaults = self.defaults.as_dict()["driving"]
            for name in ("model", "enter_threshold", "keep_threshold"):
                if options["driving"][name] == defaults[name]:
                    del options["driving"][name]
            for key in ("equipment", "radial", "shortcuts"):
                selected, default = getattr(self.feedback, key), getattr(self.defaults, key)
                if selected == default:
                    del options[key]
                elif selected == replace(default, enabled=selected.enabled):
                    options[key] = {"enabled": selected.enabled}
                elif key == "radial" and selected == replace(default, enabled=selected.enabled, icons=selected.icons):
                    options[key] = {"enabled": selected.enabled, "icons": selected.icons}
            data["detection"].update(options)
        temp = self.folder / f"profile-{uuid4().hex}.tmp"
        try:
            temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            for delay in (.015, .04, .09, None):
                try:
                    temp.replace(self.path)
                    break
                except PermissionError:
                    # Windows readers can briefly hold a share lock on a just-saved file.
                    if delay is None:
                        raise
                    time.sleep(delay)
        finally:
            with suppress(OSError):
                temp.unlink(missing_ok=True)
        # Retire only our own formerly referenced crops, after the new JSON is durable.
        icons = {i["icon"] for i in self.items}
        for old in (self.local_icons - icons) | (self.local_visuals - visuals):
            path = self.folder / old
            if (re.fullmatch(r"(icons|visuals)/[0-9a-f]{32}\.png", old)
                    and self.folder.resolve() in path.resolve().parents):
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
        self.local_icons = icons
        self.local_visuals = visuals
        self.pending_visuals.clear()


def hud_icon(image, hud=None):
    """Find a bright HUD glyph independently of the changing background and counters."""
    pixels = np.asarray(image.convert("RGB"))
    if hud and hud.get("classifier") == "cnn":
        if "extractor" in hud:
            icon = hud_extractor(hud["extractor"])(pixels)
            return Image.fromarray(icon) if icon is not None else None
        component = candidate(pixels)
        return Image.fromarray(component.mask) if component else None
    mask = legacy_mask(pixels)
    return Image.fromarray(mask) if mask is not None else None


def shape_match(icon, shapes):
    # Compare coarse cell occupancy, not the original screenshot pixels.
    grid = cv2.resize(np.asarray(icon), (6, 4), interpolation=cv2.INTER_AREA).flatten() / 255.
    aspect = icon.width / icon.height
    by_preset = {}
    for shape in shapes:
        ratio = aspect / shape["aspect"]
        if not .82 <= ratio <= 1.22:
            continue
        density = np.array(list(shape["density"]), dtype=float) / 9
        score = 1 - float(np.mean(np.abs(grid - density))) - .35 * abs(ratio - 1)
        key = shape["preset"]
        if key not in by_preset or score > by_preset[key][0]:
            by_preset[key] = (score, shape)
    ranked = sorted(by_preset.values(), key=lambda pair: pair[0], reverse=True)
    if not ranked:
        return None, 0.
    score, shape = ranked[0]
    if score < .83 or (len(ranked) > 1 and score - ranked[1][0] < .05):
        return None, score
    return shape, score


class Detector(StableMatch):
    def __init__(self, pack):
        self.templates = []
        self.icon_error = ""
        for item in pack.items:
            try:
                image = pack.image(item)  # Reject invalid paths even if another icon is usable.
            except OSError:
                self.icon_error = "Some saved HUD icons are unavailable"
                continue
            try:
                self.templates.append((item, signature(image)))
            except (ValueError, cv2.error):
                self.icon_error = "Some saved HUD icons are unavailable"
        self.hud = pack.hud
        self.model = None
        self.model_error = ""
        if self.hud and self.hud.get("classes") and pack.model_path:
            try:
                classifier = CnnModel if self.hud.get("classifier") == "cnn" else HudModel
                self.model = classifier(pack.model_path, self.hud["classes"])
            except (OSError, cv2.error):
                self.model_error = " · HUD model unavailable"
        self.reset()

    def reset(self):
        super().reset()
        self.location = ""

    def match(self, image):
        if self.hud:
            image = hud_icon(image, self.hud)
            if image is None:
                return None, 0.
        try:
            frame = signature(image)
        except ValueError:
            return None, 0.
        scores = [(float(cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)[0, 0]), item)
                  for item, template in self.templates]
        if not scores or max(s for s, _ in scores) < .85:
            if self.hud:
                if self.model is not None:
                    try:
                        item, score = self.model.predict(image)
                        return (None if score < self.hud.get("confidence", 0) else item), score
                    except (cv2.error, ValueError):
                        self.model = None
                        self.model_error = " · HUD model unavailable"
                return shape_match(image, self.hud.get("shapes", []))
            return None, max([0.] + [s for s, _ in scores])
        scores.sort(key=lambda pair: pair[0], reverse=True)
        best, item = scores[0]
        if len(scores) > 1 and best - scores[1][0] < .04:
            return None, max(0., best)
        return item, best

    def update(self, image, now):
        return self.update_regions([("HUD", image)], now)

    def update_regions(self, images, now):
        """Collapse every search area into a single vote per frame before debouncing."""
        results = [(name, *self.match(image)) for name, image in images]
        found = [(name, item, score) for name, item, score in results if item]
        self.location = ""
        if found and len({item["preset"] for _, item, _ in found}) == 1:
            self.location, candidate, score = max(found, key=lambda match: match[2])
        else:
            if found:
                self.location = "HUD conflict"
            candidate = None
            score = max((score for _, _, score in results), default=0.)
        return self.accept(candidate, score, now)
