"""Windows client-area capture. Each monitor owns its capture handle and result."""

import ctypes
from ctypes import wintypes
import threading
import time

from PIL import Image, ImageGrab

from src.detection.dynamic import bounds, Detector
from src.detection.driving import CarDetector, DrivingState
from src.windows.game_watch import foreground_exe


def capture_status(exe, current):
    return f"Waiting for {exe} · in front: {current or 'unknown'}"


def read_frame(screen, box):
    left, top, w, h = box
    try:
        shot = screen.grab({"left": left, "top": top, "width": w, "height": h})
        frame = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        if frame.getbbox():
            return frame
    except Exception:
        # Some Windows display configurations fail the primary GDI copy.
        pass
    frame = ImageGrab.grab(bbox=(left, top, left + w, top + h), all_screens=True)
    if not frame.getbbox():
        raise ValueError("Black frame. Try borderless windowed mode or Open screenshot.")
    return frame


def grab_game(screen, exe, region=None, *, center=False):
    """Return None on focus loss. Only calibration needs a whole client frame."""
    user = ctypes.windll.user32
    hwnd = user.GetForegroundWindow()
    if not hwnd or foreground_exe(hwnd) != exe or user.IsIconic(hwnd):
        return None
    rect, point = wintypes.RECT(), wintypes.POINT()
    if not user.GetClientRect(hwnd, ctypes.byref(rect)) or not user.ClientToScreen(hwnd, ctypes.byref(point)):
        return None
    client = (point.x, point.y, rect.right, rect.bottom)
    left, top, w, h = bounds(client, region or (0, 0, 1, 1))
    if center:
        side = min(w, h)
        left += (w - side) // 2
        top += (h - side) // 2
        w = h = side
    if user.GetForegroundWindow() != hwnd:
        return None
    frame = read_frame(screen, (left, top, w, h))
    if user.GetForegroundWindow() != hwnd:
        return None
    return frame


def capture_once(exe, region):
    from mss import MSS
    set_dpi = ctypes.windll.user32.SetThreadDpiAwarenessContext
    set_dpi.restype = ctypes.c_void_p
    previous = set_dpi(-4)
    try:
        with MSS() as screen:
            image = grab_game(screen, exe, region)
    finally:
        if previous:
            set_dpi(ctypes.c_void_p(previous))
    if image is None:
        raise ValueError(f"{exe} lost focus. Try F8 in game or Open screenshot.")
    return image


class Monitor(threading.Thread):
    """Sample only the visual sources enabled for this game."""

    def __init__(self, pack):
        super().__init__(daemon=True)
        self.exe, self.region = pack.exe, pack.region
        self.hud_areas = pack.hud_areas
        self.detector = None
        self.hud_error = ""
        if pack.uses_icons:
            try:
                self.detector = Detector(pack)
            except (OSError, ValueError):
                # A missing personal crop must not disable the other two sources.
                self.hud_error = " · HUD unavailable (check saved icons)"
        self.check_driving = pack.feedback.driving
        self.done = threading.Event()
        self.result = (None, "Waiting for game…" if self.detector or self.check_driving else "No screen capture")
        self.last_match = ""
        self.driving = DrivingState()
        self.pedal = False
        self.car_model = None
        self.driving_error = ""

    def sample(self, screen, now):
        """A driving-only game never requests a full frame or an icon crop."""
        frames = []
        if self.detector:
            for area in self.hud_areas:
                frame = grab_game(screen, self.exe, list(area.region))
                if frame is None:
                    self.observe(None, now)
                    return
                frames.append((area.name, frame))
        if self.check_driving and not self.driving_error and self.driving.due(now, self.pedal):
            scene = grab_game(screen, self.exe, center=True)
            if scene is None:
                self.observe(None, now)
                return
            try:
                if self.car_model is None:
                    self.car_model = CarDetector()
                self.driving.observe(self.car_model.score(scene), now)
                if self.driving.active:
                    self.last_match = " · Last match: Driving"
            except Exception:
                # Model initialization/inference can fail independently of HUD matching.
                self.driving.reset()
                self.driving_error = " · Driving unavailable"
        if self.detector:
            self.observe(frames, now)
        else:
            self.result = (None, "Driving ready · use L2 or R2 in chase view" if not self.driving_error
                           else self.driving_error.lstrip(" ·"))

    def observe(self, frame, now):
        if frame is None:
            if self.detector:
                self.detector.reset()
            self.driving.reset()
            self.result = (None, "Paused · game is in the background" + self.last_match)
            return
        if not self.detector:
            return
        frames = frame if isinstance(frame, list) else [("HUD", frame)]
        item, score = self.detector.update_regions(frames, now)
        name = f"{item['name']} · {item['preset']}" if item else "Base profile"
        if self.driving.active:
            self.last_match = " · Last match: Driving"
        elif item and item == self.detector.previous:
            self.last_match = f" · Last match: {name}"
        location = f" · {self.detector.location}" if self.detector.location else ""
        self.result = (item, f"{name}{location} · match {score:.0%}" + self.driving_error + self.detector.model_error)

    def run(self):
        try:
            from mss import MSS
            # Keep client coordinates in physical pixels even on mixed-DPI displays.
            ctypes.windll.user32.SetThreadDpiAwarenessContext(-4)
            with MSS() as screen:
                while not self.done.is_set():
                    try:
                        self.sample(screen, time.monotonic())
                    except Exception as exc:
                        self.observe(None, time.monotonic())
                        self.result = (None, f"Capture paused · {exc}")
                        self.done.wait(.85)
                    self.done.wait(.15)
        except Exception as exc:
            self.result = (None, f"Cannot start capture · {exc}")
