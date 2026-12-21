"""Windows client-area capture. Each monitor owns its capture handle and result."""

import ctypes
from ctypes import wintypes
import threading
import time

from PIL import Image, ImageGrab

from src.detection.dynamic import bounds
from src.detection.manager import DetectionManager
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


class FocusLost(Exception):
    """Stop the complete cycle if the game stops owning the foreground window."""


class Monitor(threading.Thread):
    """Own the Windows capture handle and share identical crops within a single cycle."""

    def __init__(self, pack):
        super().__init__(daemon=True)
        self.exe = pack.exe
        self.manager = DetectionManager(pack)
        self.done = threading.Event()
        self.pedal = False
        self.paused = False
        self._lock = threading.Lock()

    def pause(self):
        """Clear recognition history exactly once when leaving a game."""
        if not self.paused:
            self.paused = True
            self.pedal = False
            with self._lock:
                self.manager.reset()

    def resume(self, pedal):
        """Restore the game's idle state while waiting for the first fresh capture."""
        self.pedal = pedal
        if self.paused:
            with self._lock:
                if self.manager.result[1].startswith("Paused"):
                    self.manager.result = (None, "Waiting for game…" + self.manager.last_match)
                self.paused = False

    def decision(self):
        """Read a complete observation without blocking Tk while a model is loading."""
        if not self._lock.acquire(blocking=False):
            return None
        try:
            return self.manager.output()
        finally:
            self._lock.release()

    def sample(self, screen, now):
        """Readers are scoped to this frame. Identical rectangles use a single capture."""
        cache = {}
        errors = []

        def grab(region=None, *, center=False):
            key = (tuple(region) if region else None, center)
            if key not in cache:
                try:
                    frame = grab_game(screen, self.exe, list(region) if region else None, center=center)
                except (ValueError, OSError) as exc:
                    # A black or unavailable crop must not block other regions or count as a closed wheel.
                    errors.append(f"Capture failed · {exc}")
                    cache[key] = None
                    return None
                if frame is None:
                    raise FocusLost
                cache[key] = frame
            return cache[key]

        with self._lock:
            if self.paused:
                return
            try:
                self.manager.process(grab, now, self.pedal)
                self.manager.capture_errors = tuple(dict.fromkeys(errors))
            except FocusLost:
                self.manager.reset()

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
                        self.manager.reset()
                        self.manager.result = (None, f"Capture paused · {exc}")
                        self.done.wait(.85)
                    # Brief overlays need more observations than persistent gameplay icons.
                    self.done.wait(.08 if self.manager.wheel or self.manager.shortcuts else .15)
        except Exception as exc:
            self.manager.reset()
            self.manager.result = (None, f"Cannot start capture · {exc}")
