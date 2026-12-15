"""Windows client-area capture. Each monitor owns its capture handle and result."""

import ctypes
from ctypes import wintypes
import threading
import time

from PIL import Image, ImageGrab

from dynamic import bounds, Detector
from game_watch import foreground_exe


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


def grab_game(screen, exe, region=None):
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
    def __init__(self, pack):
        super().__init__(daemon=True)
        self.exe, self.region = pack.exe, pack.region
        self.detector = Detector(pack)
        self.done = threading.Event()
        self.result = (None, "Waiting for game…")
        self.last_match = ""

    def observe(self, frame, now):
        if frame is None:
            self.detector.reset()
            self.result = (None, "Paused · game is in the background" + self.last_match)
            return
        item, score = self.detector.update(frame, now)
        name = f"{item['name']} · {item['preset']}" if item else "Base profile"
        if item and item == self.detector.previous:
            self.last_match = f" · Last match: {name}"
        self.result = (item, f"{name}   ·   match {score:.0%}")

    def run(self):
        try:
            from mss import MSS
            # Keep client coordinates in physical pixels even on mixed-DPI displays.
            ctypes.windll.user32.SetThreadDpiAwarenessContext(-4)
            with MSS() as screen:
                while not self.done.is_set():
                    try:
                        frame = grab_game(screen, self.exe, self.region)
                        self.observe(frame, time.monotonic())
                    except Exception as exc:
                        self.detector.reset()
                        self.result = (None, f"Capture paused · {exc}")
                        self.done.wait(.85)
                    self.done.wait(.15)
        except Exception as exc:
            self.result = (None, f"Cannot start capture · {exc}")
