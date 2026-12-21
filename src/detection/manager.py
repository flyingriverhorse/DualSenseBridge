"""Combine independent visual sources for one foreground game.

Screen access is supplied by the caller so the same session can replay saved crops.
No detector reads the controller report or writes an effect directly.
"""

from dataclasses import dataclass

import cv2

from src.detection.driving import CarDetector, ChaseModel, DrivingState
from src.detection.dynamic import Detector
from src.detection.equipment import EquipmentDetector
from src.detection.radial import RadialDetector
from src.detection.shortcuts import ShortcutDetector
from src.detection.stability import MATCH_GRACE_SECONDS


@dataclass(frozen=True)
class Decision:
    """One result for the desktop loop, including whether button actions should pause."""

    item: dict | None
    status: str
    suspend_buttons: bool = False
    idle: bool = False
    wheel_selection: str | None = None
    match_score: float | None = None


class DetectionManager:
    """Combine item and driving observations while excluding open menu frames."""

    def __init__(self, pack):
        self.settings = pack.feedback
        self.hud_areas = pack.hud_areas
        self.detector = self.wheel = self.equipment = self.shortcuts = None
        self.errors = []
        if pack.uses_icons:
            try:
                icons = Detector(pack)
                if icons.icon_error:
                    if not icons.templates and not pack.hud:
                        raise ValueError(icons.icon_error)
                    self.errors.append(icons.icon_error)
                self.detector = icons
            except (OSError, ValueError, cv2.error):
                self.errors.append("HUD unavailable (check saved icons)")
        self.idle = pack.hud.get("idle") if self.detector and pack.hud else None
        self.keep_hud = bool(pack.hud and pack.hud.get("keep_last") is True)
        if self.settings.equipment.enabled:
            self.equipment = EquipmentDetector(pack)
        if self.settings.shortcuts.enabled:
            try:
                self.shortcuts = ShortcutDetector(pack)
            except (OSError, ValueError, cv2.error):
                self.errors.append("Shortcut HUD unavailable (check saved icons)")
        if self.settings.radial.enabled:
            if (self.settings.radial.tracks_marker or self.detector
                    or (self.equipment and self.equipment.available)):
                try:
                    self.wheel = RadialDetector.from_pack(pack)
                    if self.wheel.reader and self.wheel.reader.warning:
                        self.errors.append(self.wheel.reader.warning)
                except (OSError, ValueError, cv2.error):
                    source = "model" if self.settings.radial.model else "reference"
                    self.errors.append(f"Radial menu unavailable (check the {source})")
            else:
                self.errors.append("Radial menu needs HUD icons or a held item view")
        self.chase_path = None
        if self.settings.driving and self.settings.drive_model:
            try:
                self.chase_path = pack.visual_model(self.settings.drive_model, pack.defaults.drive_model)
            except (ValueError, OSError):
                self.errors.append("Driving model missing · using NanoDet")
        self.driving = (DrivingState(enter_score=self.settings.drive_enter, keep_score=self.settings.drive_keep)
                        if self.chase_path else DrivingState())
        self.driving_error = ""
        self.car_model = None
        self.last_match = ""
        self.last_wheel = ""
        self.reset()
        self.result = (None, "Waiting for game…" if self.available else "No screen capture")

    @property
    def available(self):
        return bool(self.detector or self.shortcuts or (self.equipment and self.equipment.available)
                    or (self.wheel and self.settings.radial.tracks_marker)
                    or (self.settings.driving and not self.driving_error))

    @property
    def warnings(self):
        messages = [*self.errors, *self.capture_errors]
        if self.detector and self.detector.model_error:
            messages.append(self.detector.model_error.lstrip(" ·"))
        if self.equipment and self.equipment.warning:
            messages.append(self.equipment.warning)
        if self.driving_error:
            messages.append(self.driving_error)
        return "".join(f" · {message}" for message in messages)

    def reset(self):
        """Require fresh observations when the game regains focus."""
        for source in (self.detector, self.wheel, self.equipment, self.shortcuts, self.driving):
            if source:
                source.reset()
        self.capture_errors = ()
        self.hold_until = 0.
        self.hud_after = 0.
        self.retained = None
        self.pending_hud = None
        self.wheel_selection = None
        self.wheel_item = None
        self.saw_highlight = False
        self.match_score = None
        self.result = (None, "Paused · game is in the background" + self.last_match)

    def _menu(self, frame, now):
        """Keep the previous effect while browsing and briefly during the equip animation."""
        if frame is None:
            # Let the remaining working sources continue independently.
            self.wheel.reset()
            self.wheel_selection = None
            self.wheel_item = None
            return False
        was_open = self.wheel.visible
        try:
            reading = self.wheel.update(frame)
        except (ValueError, cv2.error):
            self.wheel = None
            self.wheel_selection = None
            self.wheel_item = None
            self.errors.append("Radial menu output unavailable")
            return False
        if reading.visible:
            self.match_score = None
            if not was_open:
                self.retained = None
                self.wheel_selection = None
                self.saw_highlight = False
                self.last_wheel = ""
                # A pre-menu frame must never confirm a post-menu match.
                for source in (self.detector, self.equipment, self.shortcuts):
                    if source:
                        source.reset()
            if reading.highlight:
                self.saw_highlight = True
            position = f" · {reading.highlight}" if reading.highlight else ""
            self.result = (self.result[0], f"Radial menu open{position} · keeping current effect")
            return True
        if was_open:
            self.wheel_selection = reading.selection
            if reading.selection:
                # This display string can survive focus loss. The live selection cannot.
                self.last_wheel = f" · Last wheel position: {reading.selection}"
            if self.settings.radial.icons and self.saw_highlight:
                # Another tab leaves the previous selection alone. An unclear new icon
                # must not leave the old resistance latched onto a different selection.
                self.wheel_item = ({"name": "Wheel", "preset": reading.preset}
                                   if reading.preset else None)
                self.hold_until = 0.
            elif self.detector or self.equipment:
                self.hold_until = now + MATCH_GRACE_SECONDS
        return False

    def _drive(self, grab, now, pedal):
        """Load a game-specific model or NanoDet on the first eligible frame."""
        if not self.settings.driving or self.driving_error:
            return
        if not self.driving.due(now, pedal or not self.settings.drive_requires_pedal):
            return
        scene = grab(center=True)
        if scene is None:
            # A failed crop is a missed observation. FocusLost resets the whole session.
            self.driving.observe(0., now)
            return
        try:
            if self.car_model is None:
                self.car_model = ChaseModel(self.chase_path) if self.chase_path else CarDetector()
            self.driving.observe(self.car_model.score(scene), now)
        except Exception:
            if self.chase_path:
                self.chase_path = self.car_model = None
                self.driving = DrivingState()
                self.errors.append("Driving model unavailable · using NanoDet")
                return
            self.driving.reset()
            self.driving_error = "Driving unavailable"
        if self.driving.active:
            self.hold_until = 0.
            self.last_match = " · Last match: Driving"

    def _shortcut(self, frame, now):
        """Give a new selection time to replace the old equipped icon."""
        reading = self.shortcuts.update(frame)
        if frame is None and not self.detector:
            self.retained = None
        if not reading:
            return
        item = reading.choice.item() if reading.choice else None
        label = f"{item['name']} · {item['preset']}" if item else "Unknown icon · base profile"
        self.retained = (item, f"Shortcut HUD · {reading.position} · {label}", reading.score)
        self.pending_hud = None
        if item:
            self.last_match = f" · Last match: {label}"
        if self.detector:
            # The old icon persists for about half a second during the swap.
            self.detector.reset()
            self.hud_after = now + .65

    def process(self, grab, now, pedal=False):
        """Read only enabled regions. An open menu hides the scene and all item icons."""
        if self.wheel and not self.driving.active:
            region = self.settings.radial.region
            if self._menu(grab(region) if region else grab(center=True), now):
                return
        if self.shortcuts and not self.driving.active:
            self._shortcut(grab(self.settings.shortcuts.region), now)
        frames = []
        if self.detector and now >= self.hud_after:
            for area in self.hud_areas:
                frame = grab(area.region)
                if frame is not None:
                    frames.append((area.name, frame))
            if not frames:
                self.detector.reset()
                self.pending_hud = None
        self._drive(grab, now, pedal)
        if self.driving.active:
            self.retained = None
            self.pending_hud = None
            if self.shortcuts:
                self.shortcuts.reset()
        view = None
        if self.equipment and self.equipment.available and not self.driving.active:
            view = grab(self.settings.equipment.region)
            if view is None:
                self.equipment.reset()
        self._choose(frames, view, now)

    def _confirm_hud(self, item, score, now):
        """A conflicting icon must persist beyond a brief equip animation or visual glitch."""
        if not item or self.detector.previous != item:
            self.pending_hud = None
            return None
        if self.retained and self.retained[0] and self.retained[0] != item:
            if not self.pending_hud or self.pending_hud[0] != item:
                self.pending_hud = item, now
            if now - self.pending_hud[1] < .45:
                return None
        self.pending_hud = None
        self.retained = (item, f"Last HUD icon · {item['name']} · {item['preset']}", score)
        return item

    def _choose(self, frames, view, now):
        """A gameplay match takes precedence over a provisional wheel choice."""
        item, status = None, "Base profile"
        self.match_score = None
        if self.detector and frames:
            item, score = self.detector.update_regions(frames, now)
            if self.keep_hud and not self.driving.active:
                item = self._confirm_hud(item, score, now)
            # A grace-period result can still refer to the previous item.
            if item and self.detector.previous == item:
                self.match_score = score
            location = f" · {self.detector.location}" if self.detector.location else ""
            status = f"{item['name']} · {item['preset']}" if item else "Base profile"
            status += f"{location} · match {score:.0%}"
        if view is not None:
            observed, score = self.equipment.update(view, now)
            # In wheel games the icon can still show the previous choice during a swap.
            if observed and (not item or self.wheel):
                item = observed
                self.match_score = score if self.equipment.previous == item else None
                status = f"Held item · {item['name']} · {item['preset']} · match {score:.0%}"
            elif not item and not frames:
                status = f"Held item · no match · {score:.0%}"
        if item:
            self.wheel_item = None
            self.hold_until = 0.
            if not self.driving.active:
                self.last_match = f" · Last match: {item['name']} · {item['preset']}"
        elif self.retained:
            item, status, self.match_score = self.retained
        elif self.wheel_item and not self.driving.active:
            item = self.wheel_item
            status = f"Wheel icon · {item['preset']}"
            self.last_match = f" · Last match: {status}"
        elif now < self.hold_until:
            item = self.result[0]
            status = "Waiting for equipped item"
        elif not frames and view is None and self.settings.driving:
            status = ("Driving ready · use L2 or R2 in chase view" if self.settings.drive_requires_pedal
                      else "Watching for chase view")
        elif self.wheel and self.settings.radial.tracks_marker and not (self.detector or self.equipment):
            status = ("No stable wheel icon · base profile" if self.wheel_selection and self.settings.radial.icons
                      else "Watching for the wheel marker")
        elif self.shortcuts and not frames and view is None:
            status = "Watching for the shortcut HUD"
        self.result = (item, status + (" · " + self.driving_error if self.driving_error else ""))

    def observe(self, frame, now):
        """Advance an offline single-region HUD replay or signal loss of focus."""
        if frame is None:
            self.reset()
        else:
            self._choose([("HUD", frame)], None, now)

    def output(self):
        """Resolve the current sources without mutating state or acquiring another frame."""
        if self.driving.active:
            return Decision({"name": "Driving", "preset": self.settings.drive_preset},
                            "Driving · automatic" + self.warnings, suspend_buttons=True)
        item, status = self.result
        idle = not item and bool(self.idle) and not status.startswith("Paused")
        if idle:
            item = {"preset": self.idle}
            if status.startswith("Base profile"):
                status = "On foot · " + ("normal triggers" if self.idle == "off" else self.idle)
        if self.driving_error:
            status = status.removesuffix(" · " + self.driving_error)
        if self.wheel_selection:
            status += self.last_wheel
        return Decision(item, status + self.warnings,
                        suspend_buttons=bool(self.wheel and self.wheel.visible), idle=idle,
                        wheel_selection=self.wheel_selection, match_score=self.match_score)
