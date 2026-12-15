"""Takes the README screenshots and the demo GIF frames of the real window on Windows.
Uses a demo engine with fixed values, so it needs no controller and changes nothing.
Run: .venv\\Scripts\\python.exe scripts\\screenshots.py   → docs\\*.png, docs\\demo.gif"""
import ctypes
import json
import math
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)     # real pixel coordinates
except Exception:
    pass

from PIL import Image, ImageGrab  # noqa: E402

from src.ui import app  # noqa: E402
from src.detection.dynamic import bounds  # noqa: E402
from src.ui import dynamic_tab  # noqa: E402
from src.games.feedback import Feedback  # noqa: E402
from scripts.demo_visuals import visual_examples  # noqa: E402

# Keep the demo's per-game settings and button rules separate from the user's profiles.
demo_dir = tempfile.TemporaryDirectory(prefix="dsb-screenshots-")
app.SETTINGS_DIR = demo_dir.name
app.SETTINGS_FILE = os.path.join(app.SETTINGS_DIR, "settings.json")
app.USER_PROFILES = os.path.join(app.SETTINGS_DIR, "my_profiles.json")
app.autostart_enabled = lambda: False
app.set_autostart = lambda on: True
with open(app.SETTINGS_FILE, "w") as f:
    json.dump({"profile": "007_first_light", "xbox": True, "audio": True, "audio_hd": True,
               "react": True, "check_updates": False,
               "audio_device": "SteelSeries Sonar - Gaming (SteelSeries Sonar Virtual Audio Device)",
               "controls": {"ls_deadzone": 8, "rs_deadzone": 6, "trigger_deadzone": 4, "trigger_full": 92,
                            "remap": {"Touchpad": "Back"}},
               "gyro": {"enabled": True, "activate": "While L2 is held", "full_speed": 120,
                        "game_deadzone": 20}}, f)
with open(app.USER_PROFILES, "w") as f:
    json.dump({"my_exploration": {"_name": "Exploration", "_exe": ["example.exe"],
                                  "L2": {"mode": "feedback", "start": 1, "strength": 2},
                                  "R2": {"mode": "slope", "start": 1, "end": 8, "start_strength": 1,
                                         "end_strength": 7}}}, f)
from src.windows import game_watch  # noqa: E402
game_watch.foreground_exe = lambda: None
game_watch.GameWatcher.start = lambda self: None
dynamic_tab.foreground_exe = lambda: "007firstlight.exe"
dynamic_tab.Monitor.start = lambda self: None
app.App.start_tray = lambda self: None


class DemoEngine:
    want_xbox = True
    last_input = ""

    def __init__(self):
        self.t = 0.0
        self.still = True          # fixed, good-looking values for the screenshots

    def set_xbox(self, on): self.want_xbox = on
    def set_profile(self, *a): pass
    def set_item(self, *a, **kwargs): pass
    def set_actions(self, actions): pass
    def set_light(self, *a): pass
    def set_react(self, on): pass
    def set_audio(self, *a): pass
    def start_test(self): pass
    def start_audio_test(self, *a): pass
    def set_preview(self, *a): pass
    def clear_preview(self): pass
    def set_mapping(self, *a): pass
    def set_gyro(self, *a): pass
    def calibrate_gyro(self): pass
    def shutdown(self): pass
    def join(self, timeout=None): pass

    def snapshot(self):
        t = self.t
        if self.still:
            l2, r2, rumble = 96, 214, (148, 64)
        else:
            l2 = int(255 * max(0, math.sin(t * 1.3)) ** 2)
            r2 = int(255 * max(0, math.sin(t * 1.3 + 2.2)) ** 2)
            rumble = (int(180 * max(0, math.sin(t * 2.0))), int(90 * max(0, math.sin(t * 3.1 + 1))))
        return {"connected": True, "name": "DualSense", "model": "dualsense", "mode": "USB",
                "battery": 85, "charging": "charging", "xbox": self.want_xbox, "hidden": True,
                "L2": l2, "R2": r2, "pedal": max(l2, r2) >= 40, "rumble": rumble, "test": "", "error": "", "vigem": True,
                "kick": r2 > 200, "audio": None, "audio_error": "",
                "audio_device": "SteelSeries Sonar - Gaming (SteelSeries Sonar Virtual Audio Device)",
                "audio_mode": "HD haptics", "sticks": (138, 120, 196, 92),
                "gyro": {"has": True, "active": True, "calibrating": False, "rates": (6.2, -34.5, 1.1),
                         "out": (0.43, 0.27)}}


def grab(root, path):
    root.update()
    time.sleep(0.25)
    root.update()
    hwnd = int(root.wm_frame(), 16)
    img = ImageGrab.grab(window=hwnd)
    img.save(path)
    return img


def main():
    import tkinter as tk
    os.makedirs(DOCS, exist_ok=True)
    root = tk.Tk()
    engine = DemoEngine()
    a = app.App(root, engine, False)
    a.tray and a.tray.stop()
    a.on_game("007firstlight.exe")
    root.geometry("+80+80")
    nb = a.nb

    for _ in range(5):
        root.update()
        time.sleep(0.1)
    a.tick()
    with Image.open("training/games/007_first_light/cnn/screenshots/qd03-106.jpg") as frame:
        x, y, w, h = bounds((0, 0, *frame.size), a.dynamic.active_pack.region)
        hud = frame.crop((x, y, x + w, y + h)).convert("RGB")
    for now in (1., 1.15):
        a.dynamic.monitor.manager.observe(hud, now)
    a.tick()
    nb.select(0)
    grab(root, os.path.join(DOCS, "screenshot-controller.png"))
    a.editor.load("my_exploration")
    a.editor.feedback_button.invoke()
    a.dynamic.change_feedback(Feedback(
        controller=True, hud=False,
        bindings=(("X", "melee_hits", "melee_swing"), ("D-pad Left", "light_all", "light_all"),
                  ("D-pad Right", "charge_hold", "charge_hold")),
        keep_after_release=("D-pad Left", "D-pad Right"),
    ))
    a.dynamic.enabled.set(True)
    a.dynamic.toggle()
    a.on_game("example.exe")
    a.open_advanced()
    a.tools.select(a.editor)
    grab(root, os.path.join(DOCS, "screenshot-editor.png"))
    a.show_screen(nb)
    for tab, name in ((a.controls, "controls"), (a.gyro, "gyro"),
                      (nb.tabs()[-1], "settings")):
        nb.select(tab)
        a.tick()
        grab(root, os.path.join(DOCS, f"screenshot-{name}.png"))

    a.manage_profiles()
    a.dynamic.pages.select(a.dynamic.options.buttons)
    grab(root, os.path.join(DOCS, "screenshot-feedback-rules.png"))
    button = a.dynamic.options.edit_binding(2)
    grab(button, os.path.join(DOCS, "screenshot-feedback-button.png"))
    button.destroy()
    a.dynamic.pages.select(a.dynamic.options)
    a.game = None
    a.tick()
    visual_examples(a.dynamic, lambda widget, key: grab(widget, os.path.join(DOCS, f"screenshot-{key}.png")))

    # Demo the actual HUD pipeline using a saved icon and an empty frame.
    a.on_game("007firstlight.exe")
    a.show_screen(nb)
    a.tick()
    engine.still = False
    frames = []
    blank = Image.new("RGB", hud.size)
    for i in range(24):
        engine.t = i * .2
        a.dynamic.monitor.manager.observe(hud if 4 <= i < 15 else blank, engine.t)
        a.tick()
        frames.append(grab(root, os.path.join(app.SETTINGS_DIR, "frame.png")).convert("P", palette=1, colors=128))
    frames[0].save(os.path.join(DOCS, "demo.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0, optimize=True)
    root.destroy()
    print("Saved tab and calibration screenshots and demo.gif under docs/")


main()
demo_dir.cleanup()
sys.stdout.flush()
os._exit(0)      # the tray icon thread would otherwise keep the process alive
